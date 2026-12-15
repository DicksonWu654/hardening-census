import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile


sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from jvm_dotnet_archives import PIPELINE, ROOT, TMP, check_space, extract_native, read_rows, stream_archive, write_rows
from jvm_dotnet import manifest_dir, result_dir

sys.path.insert(0, str(PIPELINE))
from scan import CANARY, FORTIFIABLE, FORTIFY_OTHER, fortified_imports
sys.path.pop(0)


HEADLINE = "x86-64 Linux glibc"
FORTIFY = ("unfortified", "partial", "fortified")
RELRO = ("none", "partial", "full")
BOOLEAN = (
    ("Canary", "canary"), ("BIND_NOW", "bind_now"), ("NX", "nx"),
    ("CET IBT", "cet_ibt"), ("CET SHSTK", "cet_shstk"),
)
PROPERTIES = ("canary", "fortify_status", "relro", "bind_now", "nx", "cet_ibt", "cet_shstk")
COMPILERS = (
    ("Rust", r"\brustc\b"),
    ("Intel", r"\b(?:Intel|oneAPI)\b"),
    ("Apple Clang", r"\bApple (?:LLVM|clang)\b"),
    ("Clang/LLVM", r"\b(?:clang|LLVM)\b"),
    ("GCC", r"\b(?:GCC|GNU C)\b"),
    ("Zig", r"\bZig\b"),
    ("GHC", r"\bGHC\b"),
)
METHOD = {
    "maven": (
        "Sonatype Central Search supplied name and group matches for JNI, native and Linux artifacts, plus named bindings "
        "and native-heavy families. The sample selected the 400 highest-ranked stable coordinates, named seeds, and additional "
        "JavaCPP, LWJGL and JavaFX bindings. The popularity proxy is the highest deps.dev direct-dependent count among the "
        "three latest stable versions published at least 180 days before the snapshot. For newer projects it uses up to "
        "three available stable versions. Unavailable dependent records contribute zero and are flagged in the candidate file. "
        "The maximum avoids directly summing repeat dependents, and the lag gives versions time to accumulate usage. This "
        "proxy measures recorded dependency relationships. The candidate frame oversamples names and groups associated with "
        "native code, and the weights describe this frame.",
        "Versions come from the Central version metadata. The stable release is preferred and alpha, beta, RC, milestone and "
        "other recognized prerelease labels are excluded. The ordinary jar and Linux x86-64 classifier jars were streamed "
        "from Central, along with generic native classifiers and supplementary platform jars. Early coordinates used an "
        "expanded platform classifier list. Later coordinates sampled Linux aarch64, Windows and macOS classifiers below "
        "24 MB. Archive members were identified by format header. Jars with ELF enter the ELF sample. "
        "PE- and Mach-O-only jars are labeled supplementary. Dependency-only jars and POMs can deliver natives through "
        "another coordinate. Their dependents are attributed to the coordinate that declares the dependency in deps.dev.",
        "Project publishers supply the JNI libraries and executables when they publish jars. A build can compile native sources "
        "in a publisher release job or bundle a native dependency prepared by another project. Central distributes the published "
        "jars. Maven and Gradle resolve the artifact and classifier. Java loaders commonly extract the library and load it "
        "from a filesystem path. The POM can identify a source repository or declare build plugins. These declarations describe "
        "the build configuration and give limited evidence about any particular embedded library.",
        "[Sonatype Central Search](https://central.sonatype.com/solrsearch/select) · "
        "[deps.dev API](https://docs.deps.dev/api/v3alpha/) · "
        "[Maven repository layout](https://maven.apache.org/repository/layout.html)",
    ),
    "nuget": (
        "The NuGet v3 Search API supplied cumulative package-level totalDownloads and the latest listed stable version. "
        "Search returned 4,000 unfiltered rows at offsets 0, 1,000, 2,000 and 3,000. Download-sorted Gallery pages "
        "191–265 supplied additional IDs, and exact package-ID queries returned their counts and stable versions. "
        "The merged IDs were deduplicated case-insensitively and sorted by totalDownloads. The first 5,000 formed the frame. "
        "Search and Gallery indexes can drift between requests. The resulting frame approximates the global top 5,000. "
        "Weights are lifetime package downloads across all versions and platforms.",
        "The flat-container ZIP directory was read with HTTP byte ranges. The screen matched native asset directories "
        "including runtimes/<RID>/native, shared-library suffixes and Windows native package or architecture paths. "
        "Candidate archives were downloaded and inspected by magic, including members beyond the matching paths. CLR PE "
        "images were excluded. Coverage is strongest for standard runtime layouts and shared-library suffixes. Unconventional "
        "extensionless payloads and native Windows-only DLLs under managed paths can escape the ZIP-directory screen.",
        "Project publishers build and package native assets, sometimes by repackaging publisher-built dependencies such as "
        "SQLite or librdkafka. NuGet distributes the nupkg. Package restore and the .NET SDK select runtime-identifier assets "
        "for deployment. The runtime or package loader resolves those assets for P/Invoke or native hosting. The nuspec can "
        "provide a repository URL and commit. It generally gives little evidence about the toolchain or release worker that "
        "produced any individual library.",
        "[NuGet Search API](https://learn.microsoft.com/en-us/nuget/api/search-query-service-resource) · "
        "[Native assets in NuGet packages](https://learn.microsoft.com/en-us/nuget/create-packages/native-files-in-net-packages) · "
        "[NuGet.org Gallery](https://www.nuget.org/packages?sortby=totalDownloads-desc)",
    ),
}


def readelf(binary, *options):
    return subprocess.run(
        ["readelf", "-W", *options, str(binary)], check=True, cwd=PIPELINE,
        capture_output=True, text=True, errors="replace", timeout=180,
    ).stdout


def symbols_from(text):
    all_symbols, imports = set(), set()
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 8 or not fields[0].removesuffix(":").isdigit():
            continue
        name = fields[7].split("@", 1)[0]
        all_symbols.add(name)
        if fields[6] == "UND" and fields[3] in {"FUNC", "NOTYPE", "OS"}:
            imports.add(name)
    return all_symbols, imports


def spot_check(row, archive_row):
    with TemporaryDirectory(prefix="spot-jvm-dotnet-", dir=TMP) as directory:
        scratch = Path(directory)
        target = scratch / "archive.zip"
        stream_archive(archive_row["url"], target, archive_row["size"], archive_row["sha256"])
        extract_root = scratch / "files"
        with zipfile.ZipFile(target) as archive:
            if not extract_native(archive, extract_root, only=row["path"]):
                raise ValueError(f"Missing member {row['path']}")
        binary = extract_root / row["path"]
        with binary.open("rb") as stream:
            same_sha = hashlib.file_digest(stream, "sha256").hexdigest() == row["sha256"]
        headers = readelf(binary, "-l")
        dynamic = readelf(binary, "-d")
        notes = readelf(binary, "-n")
        dynsyms = readelf(binary, "--dyn-syms")
        symbol_text = readelf(binary, "-s")
        stack = next((line.strip() for line in headers.splitlines() if "GNU_STACK" in line), "")
        relro = next((line.strip() for line in headers.splitlines() if "GNU_RELRO" in line), "")
        now = [line.strip() for line in dynamic.splitlines()
               if re.search(r"\(BIND_NOW\)|\(FLAGS\).*\bBIND_NOW\b|\(FLAGS_1\).*\bNOW\b", line)]
        features = [line.strip() for line in notes.splitlines() if "x86 feature:" in line]
        all_symbols, _ = symbols_from(symbol_text)
        _, imports = symbols_from(dynsyms)
        protected = sorted(set(fortified_imports(imports)) | (imports & FORTIFY_OTHER))
        fortifiable = sorted(imports & FORTIFIABLE)
        if protected:
            fortify = "partial" if fortifiable else "fortified"
        else:
            fortify = "unfortified" if fortifiable else "not_applicable"
        properties = dict(canary=bool(all_symbols & CANARY), fortify_status=fortify,
                          relro=("full" if now else "partial") if relro else "none", bind_now=bool(now),
                          nx=bool(stack) and "E" not in "".join(stack.split()[6:-1]),
                          cet_ibt=any(re.search(r"\bIBT\b", line) for line in features),
                          cet_shstk=any(re.search(r"\bSHSTK\b", line) for line in features))
        evidence = dict(
            relevant_program_headers=[line for line in (stack, relro) if line],
            binding=now, notes=features, canary_symbols=sorted(all_symbols & CANARY),
            checked_imports=protected, fortifiable_imports=fortifiable,
            glibc=[line.strip() for line in dynamic.splitlines() if "[libc.so.6]" in line],
        )
        return dict(package=row["package"], artifact=row["artifact"], path=row["path"], url=archive_row["url"],
                    binary_sha256_matches=same_sha, sha256=row["sha256"],
                    scanner={key: row[key] for key in PROPERTIES}, readelf=properties, evidence=evidence,
                    checked_date=datetime.now(timezone.utc).isoformat(timespec="seconds"))


def spot_candidates(binaries, manifest):
    by_package = defaultdict(list)
    for row in binaries:
        if row.get("platform") == HEADLINE and row["size"] <= 65_000_000:
            by_package[row["package"]].append(row)
    choices = [max(rows, key=lambda row: (row["fortify_status"] != "not_applicable", row["canary"], -row["size"]))
               for rows in by_package.values()]
    choices.sort(key=lambda row: (manifest[(row["package"], row["artifact"])]["rank"], row["package"]))
    if len(choices) <= 10:
        return choices
    selected = [choices.pop(0)]
    features = set()
    while len(selected) < 10:
        latest = selected[-1]
        features.update((key, latest[key]) for key in PROPERTIES)
        choices.sort(key=lambda row: (
            -sum((key, row[key]) not in features for key in PROPERTIES),
            manifest[(row["package"], row["artifact"])]["rank"],
            row["package"],
        ))
        selected.append(choices.pop(0))
    return selected


def refresh_spots(ecosystem, binaries, manifest):
    path = result_dir(ecosystem) / "readelf_spot_checks.jsonl"
    checks = []
    for row in spot_candidates(binaries, manifest):
        check = spot_check(row, manifest[(row["package"], row["artifact"])])
        checks.append(check)
        print(f"{ecosystem} readelf: {row['package']} {row['path']} "
              f"{check['scanner'] == check['readelf'] and check['binary_sha256_matches']}", flush=True)
        write_rows(path, checks)
    return checks


def ratio(num, denominator):
    pct = 100 * num / denominator if denominator else 0
    return f"{num:,} / {denominator:,} ({pct:.1f}%)" if denominator else f"{num:,} / 0"


def packages(binaries):
    groups = defaultdict(dict)
    for row in binaries:
        if row.get("platform") == HEADLINE:
            groups[row["package"]][row["sha256"]] = row
    return groups


def package_class(rows):
    values = {key: all(row[key] for row in rows) for _, key in BOOLEAN}
    values["relro"] = min((row["relro"] for row in rows), key=RELRO.index)
    applicable = [row["fortify_status"] for row in rows if row["fortify_status"] in FORTIFY]
    values["fortify_status"] = min(applicable, key=FORTIFY.index) if applicable else "not_applicable"
    return values


def rates(binaries, universe):
    grouped = packages(binaries)
    values = {name: package_class(list(rows.values())) for name, rows in grouped.items()}
    weights = {name: universe[name]["popularity"] for name in grouped}
    weight_total = sum(weights.values())
    unique = [row for rows in grouped.values() for row in rows.values()]
    yield "| Protection | Packages | Popularity weight | Distinct ELF per package |"
    yield "|---|---:|---:|---:|"
    for title, key, expected in [
        ("Canary", "canary", True),
        *[(f"FORTIFY {value.replace('not_applicable', 'n.a.')}", "fortify_status", value)
          for value in (*FORTIFY[::-1], "not_applicable")],
        *[(f"RELRO {value}", "relro", value) for value in RELRO[::-1]],
        *[(title, key, True) for title, key in BOOLEAN[1:]],
    ]:
        matches = [name for name, value in values.items() if value[key] == expected]
        matched_binaries = sum(row[key] == expected for row in unique)
        yield (f"| {title} | {ratio(len(matches), len(grouped))} | "
               f"{ratio(sum(weights[name] for name in matches), weight_total)} | "
               f"{ratio(matched_binaries, len(unique))} |")


def stable_text(value):
    return str(value).replace("|", "&#124;").replace("\n", " ").replace("`", "'")


def compiler_group(comments):
    if not comments:
        return "No .comment"
    groups = set()
    for comment in comments:
        family = next((label for label, pattern in COMPILERS if re.search(pattern, comment, re.I)), None)
        if family:
            groups.add(family)
    return " + ".join(sorted(groups)) or "Unclassified .comment"


def count_table(heading, rows, value):
    yield f"| {heading} | Count |"
    yield "|---|---:|"
    for name, count in Counter(value(row) for row in rows).most_common():
        yield f"| {stable_text(name)} | {ratio(count, len(rows))} |"


def signature_table(rows):
    counts = Counter(comment for row in rows for comment in set(row["compiler_comments"]))
    yield "| Most frequent verbatim .comment signatures | Distinct ELF per package |"
    yield "|---|---:|"
    for signature, count in counts.most_common(15):
        yield f"| {stable_text(signature)} | {ratio(count, len(rows))} |"


def spots_table(spots):
    if not spots:
        yield "Fresh-download readelf checks are pending."
        return
    matches = sum(check["scanner"] == check["readelf"] and check["binary_sha256_matches"] for check in spots)
    yield f"{matches} / {len(spots)} fresh downloads matched both SHA-256 and all seven scanner fields."
    yield "Checks span packages and prioritize new protection outcomes. The JSONL preserves the member path and readelf excerpts."
    yield ""
    yield "| Package | ELF member | Canary | FORTIFY | RELRO | NOW | NX | IBT | SHSTK | Match |"
    yield "|---|---|---|---|---|---|---|---|---|---|"
    for check in spots:
        observed = check["readelf"]
        properties = ["yes" if observed[key] is True else "no" if observed[key] is False
                      else observed[key].replace("not_applicable", "n.a.") for key in PROPERTIES]
        match = "yes" if check["scanner"] == observed and check["binary_sha256_matches"] else "no"
        cells = [stable_text(check["package"]), f"`{stable_text(check['path'])}`", *properties, match]
        yield "| " + " | ".join(cells) + " |"


def scope_lines(ecosystem, candidate_rows, done, manifests, binaries):
    selected = sum(row["selected"] for row in candidate_rows)
    native = {row["name"] for row in manifests}
    elf = {row["name"] for row in manifests if row["elf_count"]}
    headline = packages(binaries)
    full_count = sum(row.get("full_downloads") or 0 for row in done)
    n_error = sum(row["status"] in {"error", "partial"} for row in done)
    failures = sum(len(row["failures"]) for row in done)
    parse_errors = sum(bool(row["parse_error"]) for row in binaries)
    yield f"- Ranked {len(candidate_rows):,} package IDs and selected {selected:,} / {len(candidate_rows):,} for screening."
    yield f"- Logged {len(done):,} / {selected:,} selected packages, including {n_error:,} / {len(done):,} with errors ({failures:,} failed operations)."
    if ecosystem == "nuget":
        skipped = sum(row["status"] == "screened" for row in done)
        range_bytes = sum((row.get("probe") or {}).get("range_bytes") or 0 for row in done)
        estimated_full_bytes = sum((row.get("probe") or {}).get("size") or 0 for row in done if row["status"] == "screened")
        yield f"- Directory screening avoided {skipped:,} / {len(done):,} full downloads."
        yield f"- Successful probes fetched {range_bytes:,} bytes by range. The screened-out archives total {estimated_full_bytes:,} bytes."
        yield f"- Completed {full_count:,} / {len(done):,} full nupkg inspections."
    else:
        planned = sum(row.get("planned") or 0 for row in done)
        yield f"- Inspected {full_count:,} / {planned:,} ordinary and classifier jars identified in matching release directories."
        expanded = sum(row["selected"] and row.get("classifier_policy") == "expanded" for row in candidate_rows)
        yield f"- Applied the expanded supplementary classifier list to {expanded:,} / {selected:,} selected coordinates."
        skipped = sum(row.get("skipped_supplementary") or 0 for row in done)
        if skipped:
            yield f"- Omitted {skipped:,} / {planned + skipped:,} jars under the supplementary classifier policy."
        positive = sum(row["selected"] and row["popularity"] > 0 for row in candidate_rows)
        yield f"- The proxy recorded at least one direct dependent for {positive:,} / {selected:,} selected coordinates."
    yield f"- Retained {len(manifests):,} / {full_count:,} downloaded archives with native binaries, including {sum(bool(row['elf_count']) for row in manifests):,} / {len(manifests):,} with ELF."
    yield f"- Found native binaries in {len(native):,} / {len(done):,} packages and ELF in {len(elf):,} / {len(done):,}."
    yield f"- Found headline ELF in {len(headline):,} / {len(elf):,} packages with ELF. The headline includes {sum(map(len, headline.values())):,} distinct ELF per package."
    yield f"- The scanner recorded {parse_errors:,} / {len(binaries):,} binary parse errors."
    if parse_errors:
        error_formats = Counter(row["format"] for row in binaries if row["parse_error"])
        yield "  Parse errors by format " + ", ".join(f"{key} {ratio(count, parse_errors)}"
                                                       for key, count in error_formats.most_common()) + "."
        error_types = Counter(row["parse_error"] for row in binaries if row["parse_error"])
        if len(error_types) <= 8:
            for error, count in error_types.most_common():
                yield f"  - {stable_text(error)} in {count:,} / {parse_errors:,} parse errors."
    repository = sum(bool(row.get("repository_url")) for row in manifests)
    build_metadata = sum(bool(row.get("build_metadata")) for row in manifests)
    yield f"- Publisher metadata supplied repository URLs for {repository:,} / {len(manifests):,} retained archives and explicit build hints for {build_metadata:,} / {len(manifests):,}."
    verified = sum(bool((row.get("integrity") or {}).get("verified")) for row in manifests)
    yield f"- Registry digests verified for {verified:,} / {len(manifests):,} retained archives. The manifest records local SHA-256 for every retained archive."


def report(ecosystem, refresh):
    output = result_dir(ecosystem)
    candidate_rows = list(read_rows(manifest_dir() / f"{ecosystem}_candidates.jsonl"))
    manifests = list(read_rows(manifest_dir() / f"{ecosystem}.jsonl"))
    done = list(read_rows(output / "done.jsonl"))
    binaries = list(read_rows(output / "elf.jsonl"))
    by_package = {row["name"]: row for row in candidate_rows}
    by_artifact = {(row["name"], row["artifact"]): row for row in manifests}
    if not done or not binaries:
        raise SystemExit(f"{ecosystem} collection has no results to report")
    expected = {(row["name"], row["version"]) for row in candidate_rows if row["selected"]}
    completed = {(row["name"], row["version"]) for row in done}
    spots = (refresh_spots(ecosystem, binaries, by_artifact) if refresh
             else list(read_rows(output / "readelf_spot_checks.jsonl")))
    language_rows = [row for rows in packages(binaries).values() for row in rows.values()]
    popularity, selection, delivery, sources = METHOD[ecosystem]
    snapshot = candidate_rows[0]["popularity_date"]
    lines = [
        f"# {'Maven Central' if ecosystem == 'maven' else 'NuGet'} native hardening census", "",
        f"Popularity snapshot {snapshot}.", "", popularity, "", selection, "", delivery, "", sources, "",
        "## Sample and platform coverage", "", *scope_lines(ecosystem, candidate_rows, done, manifests, binaries), "",
        "The headline includes ELF64 x86-64 executables and shared objects with explicit glibc dependency, "
        "interpreter, symbol-version or target evidence. Musl, other operating systems, unresolved libc, other "
        "architectures, PE, Mach-O and debug companions are tabulated separately. The platform table counts archive member occurrences.", "",
        *count_table("Platform", binaries, lambda row: row.get("platform", "Unclassified")), "",
        "## x86-64 Linux glibc hardening", "",
        "Each package contributes once. Canary, BIND_NOW, NX and CET require the property on every distinct headline "
        "binary in the package. RELRO uses the weakest observed category. FORTIFY uses the weakest applicable category "
        "and assigns n.a. when all headline binaries lack both checked and fortifiable imports. Binary weights deduplicate "
        "identical bytes within a package. Popularity weights count each package once and use the popularity proxy above. "
        "FORTIFY and canary are symbol-based signals. CET uses ELF GNU property notes.", "",
        *rates(binaries, by_package), "",
        "## Compiler signatures and language", "",
        "Compiler families come from .comment strings. Co-occurring signatures can reflect linked objects compiled with "
        "different toolchains. Language is the scanner's inference from symbols, dependencies, comments and build metadata "
        "markers in the ELF. Both tables use distinct headline ELF per package.", "",
        *count_table("Compiler signatures", language_rows, lambda row: compiler_group(row["compiler_comments"])), "",
        *signature_table(language_rows), "",
        *count_table("Language evidence", language_rows, lambda row: row["language"]), "",
        "## Fresh-download readelf spot checks", "", *spots_table(spots), "",
        "## Reproduce", "",
        "Run from the pipeline directory with the existing Python 3.12 environment.", "",
        "\x60\x60\x60sh",
        'export TMPDIR="$(pwd -P)/../data/tmp"',
        f"nice -n 10 .venv/bin/python3 -I eco/jvm_dotnet.py {ecosystem} run --retry-errors",
        f"nice -n 10 .venv/bin/python3 -I eco/jvm_dotnet_report.py {ecosystem} --spot-check",
        "\x60\x60\x60", "",
    ]
    if expected != completed:
        lines[2:2] = ["Collection is in progress. Rates below describe the published rows to date.", ""]
    target = ROOT / "reports" / "eco" / f"{ecosystem}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    print(target)
    for line in scope_lines(ecosystem, candidate_rows, done, manifests, binaries):
        print(line)
    for line in rates(binaries, by_package):
        print(line)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ecosystem", choices=("maven", "nuget"))
    parser.add_argument("--spot-check", action="store_true")
    args = parser.parse_args()
    if Path.cwd().resolve() != PIPELINE:
        parser.error(f"Run from {PIPELINE}")
    check_space(baseline=True)
    report(args.ecosystem, args.spot_check)


if __name__ == "__main__":
    main()
