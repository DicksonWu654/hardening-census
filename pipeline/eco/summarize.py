import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.append(str(Path(__file__).resolve().parent))
from transport import PIPELINE, paths, read_rows

GNU_GEMS = {"x86_64-linux", "x86_64-linux-gnu"}
MUSL = re.compile(r"(?:^|[/_.-])musl(?:$|[/_.-])", re.I)
RUBY_NON_GLIBC = {("libddwaf", "2.0.1.1.0", "x86_64-linux")}
GLIBC_NEEDED = {"libc.so.6", "libm.so.6", "libpthread.so.0", "ld-linux-x86-64.so.2"}
ELF_METRICS = (
    ("Canary", "canary", True), ("FORTIFY fortified", "fortify_status", "fortified"),
    ("FORTIFY partial", "fortify_status", "partial"), ("FORTIFY unfortified", "fortify_status", "unfortified"),
    ("FORTIFY n.a.", "fortify_status", "not_applicable"),
    ("RELRO full", "relro", "full"), ("RELRO partial", "relro", "partial"),
    ("RELRO none", "relro", "none"), ("BIND_NOW", "bind_now", True), ("NX", "nx", True),
    ("CET IBT", "cet_ibt", True), ("CET SHSTK", "cet_shstk", True),
)
MACH_METRICS = (
    ("Canary", "canary", True), ("FORTIFY checked import", "fortify", True),
    ("PIE (executables)", "pie", True), ("arm64e", "arm64e", True),
)
METHOD = """The package column counts packages with at least one eligible file or slice carrying the listed property. The popularity column assigns each such package its full download or install count once per row. Separate files in one package can put it in several FORTIFY or RELRO categories, so those package rates can sum to more than 100%. File counts for FORTIFY and RELRO are mutually exclusive. Popularity includes other versions and platforms.

Canary and FORTIFY use symbol evidence. A compiler can emit a canary only for functions that meet its protection criteria. FORTIFY compares checked imports with candidate unchecked imports, which can remain when an individual call is safe or ineligible. NX requires a non-executable PT_GNU_STACK marker. CET requires the corresponding GNU property note. ELF rates cover linked executables and shared objects with successful parses. The glibc-targeted scope follows the published tag and excludes files whose paths or dependencies identify musl. Shared objects can have no direct libc dependency and still load into a glibc process. Standalone executables without any declared shared-library dependencies remain outside the headline. Compiler and linker flags cannot be inferred unambiguously from these properties.
"""


def fraction(value, total):
    return f"{value:,}/{total:,} ({100 * value / total:.2f}%)" if total else f"{value:,}/{total:,} (n.a.)"


def headline(row, ecosystem):
    platforms = GNU_GEMS if ecosystem == "rubygems" else {"x86_64_linux"}
    return (row["artifact_platform"] in platforms and row["format"] == "elf"
            and row["machine"] == "EM_X86_64" and row["elf_type"] in {"EXEC", "DYN"}
            and not row["parse_error"] and not row["path"].endswith((".debug", ".dbg", ".snapshot"))
            and (row["is_shared_object"] or bool(row["needed"]))
            and (ecosystem != "rubygems" or (row["package"], row["version"], row["artifact_platform"]) not in RUBY_NON_GLIBC)
            and not MUSL.search(row["path"]) and not any(map(MUSL.search, row["needed"])))


def macho(rows, ecosystem):
    for row in rows:
        if row["format"] != "mach_o" or row["parse_error"]:
            continue
        if ecosystem == "homebrew" and not row["artifact_platform"].startswith("arm64_"):
            continue
        for item in row["slices"]:
            if item["machine"] == "ARM64" and item.get("file_type") in {2, 6, 8}:
                yield dict(item, package=row["package"], artifact=row["artifact"],
                           fortify=bool(item["fortify_chk_imports"]),
                           pie=item["pie"] if item["file_type"] == 2 else None)


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |",
                      *("| " + " | ".join(row) + " |" for row in rows)])


def stat_table(rows, metrics, weights, unit):
    counts = []
    for label, field, wanted in metrics:
        eligible = [row for row in rows if row[field] is not None]
        present = [row for row in eligible if row[field] == wanted]
        possible_packages = {row["package"] for row in eligible}
        actual_packages = {row["package"] for row in present}
        counts.append((label, fraction(len(present), len(eligible)),
                       fraction(len(actual_packages), len(possible_packages)),
                       fraction(sum(weights[p] for p in actual_packages), sum(weights[p] for p in possible_packages))))
    return table(["Property", unit, "Packages with evidence", "Popularity weight"], counts)


def package_gaps(rows, weights):
    fortify = [row for row in rows if row["fortify_status"] != "not_applicable"]
    gaps = (
        ("At least one file without canary evidence", rows, lambda row: not row["canary"]),
        ("At least one FORTIFY-eligible file with unchecked imports", fortify,
         lambda row: row["fortify_status"] in {"partial", "unfortified"}),
        ("At least one file without full RELRO", rows, lambda row: row["relro"] != "full"),
    )
    counts = []
    for label, eligible, metric in gaps:
        possible = {row["package"] for row in eligible}
        affected = {row["package"] for row in eligible if metric(row)}
        denominator = sum(weights[name] for name in possible)
        counts.append((label, fraction(len(affected), len(possible)),
                       fraction(sum(weights[name] for name in affected), denominator)))
    return table(["Gap", "Affected eligible packages", "Popularity weight"], counts)


def compiler_family(comments):
    families = set()
    for comment in comments:
        for family, pattern in (("GCC", r"\bGCC\b"), ("Clang/LLVM", r"\b(?:clang|LLVM)\b"),
                                ("rustc", r"\brustc\b"), ("Zig", r"\bzig\b"),
                                ("Intel", r"\bIntel\b")):
            if re.search(pattern, comment, re.I):
                families.add(family)
    return " + ".join(sorted(families)) if families else ("other .comment" if comments else "no .comment")


def distribution(rows, label, key):
    counts = Counter(map(key, rows))
    return table([label, "ELF files"], [(value, fraction(n, len(rows))) for value, n in counts.most_common()])


def format_inventory(rows):
    counts = Counter((row["artifact_platform"], row["format"], str(row["machine"] or "unknown")) for row in rows)
    return table(["Published tag", "Format", "Machine", "Files"],
                 [(*key, f"{n:,}/{len(rows):,}") for key, n in sorted(counts.items())])


def packaging(artifacts, done, rows, inventory, ecosystem):
    scanned = {row["artifact"] for row in done}
    native = {row["artifact"] for row in rows}
    groups = defaultdict(list)
    for row in artifacts:
        tag = row["platform"]
        if ecosystem == "homebrew":
            group = "x86-64 Linux" if tag == "x86_64_linux" else "arm64 macOS"
        else:
            group = ("x86-64 Linux GNU candidate" if tag in GNU_GEMS else
                     "x86-64 Linux musl" if tag == "x86_64-linux-musl" else
                     "Generic ruby gem" if tag == "ruby" else "Other native platform gem")
        groups[group].append(row)
    counts = []
    for group, sample in groups.items():
        total = sum(row["mac_requested"] for row in inventory) if group == "arm64 macOS" else len(inventory)
        names = {row["name"] for row in sample}
        processed = sum(row["artifact"] in scanned for row in sample)
        with_binaries = sum(row["artifact"] in native for row in sample)
        counts.append((group, f"{len(names):,}/{total:,}", f"{processed:,}/{len(sample):,}",
                       f"{with_binaries:,}/{processed:,}"))
    return table(["Artifact scope", "Ranked packages with candidate", "Scanned artifacts",
                  "Artifacts containing native files"], counts)


def ruby_intro(inventory, binaries, done):
    total = len(inventory)
    complete = [row for row in inventory if not row.get("inventory_error")]
    done_source = {row["name"] for row in done if row["platform"] == "ruby"}
    native_source = {row["package"] for row in binaries if row["artifact_platform"] == "ruby"}
    c_ext = [row for row in complete if row["source_extensions"] and row["source_c_files"]]
    source_complete = [row for row in c_ext if row["name"] in done_source]
    source_only = [row for row in source_complete if row["name"] not in native_source
                   and set(row["available_platforms"]) <= {"ruby", "java", "jruby"}]
    linux_compile = [row for row in source_complete if not (set(row["available_platforms"]) & GNU_GEMS)
                     and row["name"] not in native_source]
    dock = [row for row in complete if any("rake-compiler-dock" in hit.lower() for hit in row["build_tool_evidence"])]
    examples = ", ".join(row["name"] for row in source_only[:12])
    requested = ("nokogiri", "grpc", "google-protobuf", "ffi", "sqlite3", "bcrypt", "sassc",
                 "libv8-node", "mini_racer", "re2", "msgpack", "json")
    named = {row["name"]: row for row in complete}
    sampled = {row["package"] for row in binaries if headline(row, "rubygems")}
    details = []
    for name in requested:
        if name not in named:
            continue
        row = named[name]
        tags = ", ".join(tag for tag in row["available_platforms"]
                         if tag in GNU_GEMS or tag == "x86_64-linux-musl")
        details.append((name, row["version"], tags or "none", "yes" if name in sampled else "none"))
    examples_table = table(["Gem", "Version", "Linux x86-64 platform variants", "Headline ELF evidence"], details)
    date = inventory[0]["popularity_date"][:10]
    return f"""I ranked {total:,} gems by project-wide lifetime downloads using the RubyGems wildcard search API on {date}. The cutoff was {inventory[-1]['popularity']:,} downloads. I inventoried {len(complete):,}/{total:,} gems via the compact index and selected the highest stable version across platforms. For gems with no stable version in the index I used the version advertised by the project API. The scan covers Linux, Darwin and native Windows variants and generic ruby gems whose specification declares extension hooks or lists filenames typical of native payloads. The ranking and inventory include gems without scan candidates. [RubyGems downloads search]({inventory[0]['popularity_source']}) · [Compact Index](https://guides.rubygems.org/rubygems-org-compact-index-api/)

Publishers compile and upload platform gems, often using rake-compiler-dock cross-compilation images in release CI. The Nokogiri 1.19.7 workflow uses the GNU Linux image. The FFI 1.17.4 Rakefile calls the tool. Across the ranking, {len(dock):,}/{total:,} generic gem specifications mention rake-compiler-dock, including grpc, google-protobuf and re2. A reference in the specification records a tool dependency or mention. Exact release flags require separate evidence. [rake-compiler-dock](https://github.com/rake-compiler/rake-compiler-dock/blob/a88ab022ecf2c37b5e1c12713ca2f5bca569af5d/README.md#L1-L35) · [Nokogiri workflow](https://github.com/sparklemotion/nokogiri/blob/v1.19.7/.github/workflows/ci.yml#L579-L604) · [FFI Rakefile](https://github.com/ffi/ffi/blob/v1.17.4/Rakefile#L127-L144)

The generic gem specification named an install-time hook and C, C++, or Objective-C source alongside that hook for {len(c_ext):,}/{total:,} ranked gems. The scan finished for {len(source_complete):,}/{len(c_ext):,} of those generic gems. Of these, {len(source_only):,}/{len(source_complete):,} shipped source only for native Ruby. Their generic archive contained no scanned native file, and the registry listed no separate native Ruby platform release. Examples include {examples}. For GNU x86-64 Linux specifically, {len(linux_compile):,}/{len(source_complete):,} lacked a generic native payload and either GNU platform tag. That count also includes gems with prebuilds for other platforms. The packaged metadata can miss extensions fetched by custom build hooks or whose source lives elsewhere. [RubyGems extensions guide](https://guides.rubygems.org/gems-with-extensions/)

{examples_table}

Static archives are outside the linked-binary rates. Fresh downloads of the x86-64 Linux libv8 and libv8-node gems contained standard ar-format libv8_monolith.a members and yielded no linked binary rows. libv8-node can supply a static dependency to mini_racer, whose generic extension compiles locally. The headline also excludes the Dart AOT snapshot and libddwaf's hybrid musl-sysroot build. libddwaf publishes it under the unqualified x86_64-linux tag, and the binary has no dynamic libc dependency. [libv8-node build model](https://github.com/rubyjs/libv8-node/blob/0d3c1477bd3a89f6d84a86cb41fae84ea1b9514e/README.md#L62-L78) · [libddwaf release CI](https://github.com/DataDog/libddwaf-rb/blob/8636ba942a50ace58f2492341ba783a7c3d34463/.github/workflows/package.yml#L10-L18) · [libddwaf build documentation](https://github.com/DataDog/libddwaf-rb/blob/8636ba942a50ace58f2492341ba783a7c3d34463/README.md#L57-L65)
"""


def brew_intro(inventory):
    total = len(inventory)
    mac = sum(row["mac_requested"] for row in inventory)
    arm = sum("arm64_linux" in row["available_platforms"] for row in inventory)
    missing_mac = [row["name"] for row in inventory if row["mac_requested"] and not
                   any(tag.startswith("arm64_") and tag != "arm64_linux" for tag in row["available_platforms"])]
    brew = "https://github.com/Homebrew/brew/blob/555f92abda69866e29cc7944cb9b3c03d419aeff"
    return f"""I ranked {total:,} currently published Homebrew/core formulae by stable installs in the Homebrew/core 365-day analytics from {inventory[0]['popularity_start_date']} through {inventory[0]['popularity_date']}. The cutoff was {inventory[-1]['popularity']:,} installs. The cohort uses current core formula names and excludes HEAD installs and third-party taps. The weight covers installs across operating systems and architectures. I selected each available x86_64_linux bottle and, among the top {mac:,}, one macOS arm64 bottle per formula with preference for the newest macOS target. Of the top {mac:,}, {len(missing_mac):,}/{mac:,} have no arm64 macOS bottle tag ({", ".join(missing_mac)}). The inventory records all advertised tags, including arm64_linux availability for {arm:,}/{total:,} ranked formulae. [Homebrew/core 365-day analytics]({inventory[0]['popularity_source']}) · [Formula JSON API](https://formulae.brew.sh/api/formula.json)

Homebrew/core centrally builds and publishes bottles. BrewTestBot builds on supported platforms during pull-request CI and uploads the bottles to GitHub Packages after approval. Homebrew automatically downloads the matching bottle when the install qualifies. This census retrieved digest-addressed blobs with scoped anonymous GHCR tokens. [Homebrew/brew Bottles.md, lines 7–26]({brew}/docs/Bottles.md#L7-L26)

At the cited Homebrew/brew revision, superenv prepends compiler shims to PATH, chooses CPU optimization flags and defaults to -O2 for GCC and -Os for other compilers. Linux overrides the optimization level to -O2. The C/C++ shim injects these flags, declared include and library paths, and a build-path remap. Linux linking adds brewed glibc search paths, runtime paths and a dynamic linker path when available. These branches have no unconditional injection of stack-protector, FORTIFY, full RELRO, PIE or x86 CET flags. The shim emits -mbranch-protection=standard for Linux arm64 when GCC is at least 9. This enables pointer authentication and BTI on that target. The macOS measurement uses the arm64e Mach-O subtype. [ENV/super.rb, lines 92–132]({brew}/Library/Homebrew/extend/ENV/super.rb#L92-L132) · [Linux ENV/super.rb, lines 35–56]({brew}/Library/Homebrew/extend/os/linux/extend/ENV/super.rb#L35-L56) · [Compiler shim, lines 320–407]({brew}/Library/Homebrew/shims/super/cc#L320-L407) · [Branch-protection condition, lines 476–478]({brew}/Library/Homebrew/shims/super/cc#L476-L478)

The Homebrew/core GCC formula configures default PIE on Linux. This provides a concrete example of a toolchain default outside the compiler shim. The bottle results also reflect the compilers, recipe options and upstream build systems in use for each release. [GCC formula, lines 116–126](https://github.com/Homebrew/homebrew-core/blob/0d9a7fc340956fa97e8180cb3884e0b7660ed30c/Formula/g/gcc.rb#L116-L126)
"""


def make_report(ecosystem, artifacts, inventory, rows, done, libraries, errors, spot):
    elf = [row for row in rows if headline(row, ecosystem)]
    weights = {row["name"]: row["popularity"] for row in inventory}
    names = {row["package"] for row in elf}
    direct = sum(bool(GLIBC_NEEDED.intersection(row["needed"])) for row in elf)
    slices = list(macho(rows, ecosystem))
    parse_errors = sum(bool(row["parse_error"]) for row in rows)
    name = "RubyGems" if ecosystem == "rubygems" else "Homebrew"
    intro = ruby_intro(inventory, rows, done) if ecosystem == "rubygems" else brew_intro(inventory)
    sections = [f"# {name} native hardening census", intro.strip(), "## Coverage",
                packaging(artifacts, done, rows, inventory, ecosystem),
                f"Artifact processing completed for {len(done):,}/{len(artifacts):,} candidates. "
                f"The scanner emitted {len(rows):,} binary rows and {len(libraries):,} bundled-library detections "
                f"from those {len(done):,} artifacts. {parse_errors:,}/{len(rows):,} binary rows record a parse error.",
                "## x86-64 Linux glibc-targeted ELF",
                f"The headline denominator is {len(elf):,}/{len(rows):,} scanned native files from "
                f"{len(names):,}/{len(inventory):,} ranked packages representing "
                f"{fraction(sum(weights[n] for n in names), sum(weights.values()))} of ranked popularity. "
                f"{direct:,}/{len(elf):,} files directly name a common glibc runtime library in their dependencies.",
                METHOD.strip(), stat_table(elf, ELF_METRICS, weights, "ELF files"), package_gaps(elf, weights),
                "## Compiler signatures and language",
                "Compiler signatures come from .comment. A file can contain strings from several toolchains "
                "or linked objects. Language is the scanner's inference from comments, symbols, dependencies "
                "and sections. In the absence of these markers, the inference is unknown.",
                distribution(elf, "Compiler family combination", lambda row: compiler_family(row["compiler_comments"])),
                distribution(elf, "Language inference", lambda row: row["language"]),
                "### Most common exact .comment strings",
                "Each file contributes once to each distinct string it contains."]
    comments = Counter(comment for row in elf for comment in set(row["compiler_comments"]))
    exact = []
    for value, n in sorted(comments.items(), key=lambda item: (-item[1], item[0]))[:20]:
        safe = value.replace("|", "&#124;").replace("<", "&lt;").replace("\n", " ").replace("\r", " ")
        exact.append((safe, fraction(n, len(elf))))
    sections.append(table(["Signature", "ELF files"], exact))
    if slices:
        mac_names = {row["package"] for row in slices}
        mac_artifacts = {row["artifact"] for row in slices}
        n = sum(row["mac_requested"] for row in inventory) if ecosystem == "homebrew" else len(inventory)
        sections.extend([
            "## macOS arm64 Mach-O",
            f"The denominator is {len(slices):,} arm64 executable, dylib and bundle slices from "
            f"{len(mac_artifacts):,} artifacts and {len(mac_names):,}/{n:,} ranked packages. "
            "PIE is measured for executable slices. FORTIFY uses checked imports and arm64e uses the CPU subtype.",
            stat_table(slices, MACH_METRICS, weights, "Arm64 slices"),
        ])
    parse_groups = Counter((row["format"], row["parse_error"].split(":", 1)[0])
                           for row in rows if row["parse_error"])
    sections.extend(["## Scanned platform inventory", format_inventory(rows)])
    if parse_groups:
        sections.append(table(["Format", "Parser error class", "Affected native files"],
                              [(*key, f"{n:,}/{len(rows):,}") for key, n in sorted(parse_groups.items())]))
    if errors:
        sections.extend(["## Outstanding artifacts",
                         "\n".join(f"- {row['artifact']} — {row['error']}" for row in errors)])
    if ecosystem == "homebrew":
        guile_cache_errors = sum(row["package"] in {"guile", "gdb"} and row["path"].endswith(".go")
                                 and bool(row["parse_error"]) for row in rows)
        if guile_cache_errors:
            sections.append(f"ELF-format Scheme caches shipped by Guile and GDB account for "
                            f"{guile_cache_errors:,}/{parse_errors:,} parser errors. "
                            "Guile loads those files as compiled Scheme modules.")
        managed = sum(row["package"] == "dotnet" and row["format"] == "pe" for row in rows)
        pe_count = sum(row["format"] == "pe" for row in rows)
        if managed:
            sections.append(f"The Linux dotnet bottle contributes {managed:,}/{pe_count:,} PE-format files "
                            "from its managed payload. The PE signature describes the container format. "
                            "These rows stay outside the Linux ELF and macOS Mach-O denominators.")
    if spot:
        sections.extend(["## Fresh-download cross-checks", spot.strip()])
    return "\n\n".join(sections) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ecosystem", choices=("rubygems", "homebrew"))
    parser.add_argument("--spot-log", type=Path)
    args = parser.parse_args()
    results, manifest = paths(args.ecosystem)
    inputs = [manifest, *(results / f"{name}.jsonl" for name in
                          ("inventory", "elf", "done", "bundled_libs", "errors"))]
    spot = args.spot_log.read_text() if args.spot_log else None
    report = make_report(args.ecosystem, *(list(read_rows(path)) for path in inputs), spot)
    directory = PIPELINE.parent / "reports" / "eco"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{args.ecosystem}.md"
    path.write_text(report, encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
