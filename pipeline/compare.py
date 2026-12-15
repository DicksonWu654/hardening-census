import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import http.client
import json
from pathlib import Path
import random
import re
from shutil import disk_usage
import subprocess
import sys
import tempfile
import threading
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import aggregate
from eco.summarize import headline as ruby_brew_headline


ROOT = aggregate.ROOT
HEADLINE = "x86-64 Linux glibc"
GROUPS = ("Publisher CI", "Central build farm", "Distro")
ZIP_ECOSYSTEMS = {"maven", "nuget"}
TARGET_ECOSYSTEMS = {"homebrew", "rubygems"}
AUDIT_ECOSYSTEMS = ("maven", "conda-forge", "debian")
AUDIT_SEED = 20261211
AUDIT_SIZE_LIMIT = 40_000_000
CANARY_AUDIT_SEED = 20261212
FIELDS = {
    "Canary missing": ("Canary", "canary", True, True),
    "FORTIFY unfortified": ("FORTIFY unfortified", "fortify_status", "unfortified", False),
    "Full RELRO missing": ("RELRO full", "relro", "full", True),
    "BIND_NOW missing": ("BIND_NOW", "bind_now", True, True),
    "NX missing": ("NX", "nx", True, True),
    "CET IBT present": ("CET IBT", "cet_ibt", True, False),
    "CET SHSTK present": ("CET SHSTK", "cet_shstk", True, False),
}


@dataclass(frozen=True)
class Ecosystem:
    name: str
    group: str
    compiler: str
    popularity: str
    explanation: str


ECOSYSTEMS = {
    "pypi": Ecosystem("PyPI", GROUPS[0], "Publisher wheel CI", "Top PyPI Packages, rolling 30-day downloads",
                     "Publishers select the wheel image, backend and flags. The measured manylinux examples "
                     "omit canary and FORTIFY markers and use partial RELRO by default, matching the large gaps "
                     "in the sampled C/C++ wheel code."),
    "npm": Ecosystem("npm", GROUPS[0], "Publisher prebuild CI", "npm API weekly downloads, ranked from ecosyste.ms",
                    "Publisher prebuilds reflect their chosen compiler, image and Node build path. "
                    "The measured node-gyp path shows that shared links can remain lazy by default. "
                    "The frozen headline includes non-C/C++ payloads whose linker defaults can differ."),
    "maven": Ecosystem("Maven Central", GROUPS[0], "Publisher JNI/release CI", "deps.dev direct dependents proxy",
                      "Publishers put JNI libraries and executables into jars or classifier artifacts. "
                      "The measured Ubuntu JNI probe gains checked imports in CMake Release while its shared link "
                      "keeps lazy binding. Central distributes artifacts produced under many such configurations."),
    "nuget": Ecosystem("NuGet", GROUPS[0], "Publisher native-asset CI", "NuGet Search lifetime totalDownloads",
                      "Publishers ship or repackage runtime-specific native assets. The SDK resolves those "
                      "assets on restore. The measured NativeAOT probe supplies its own link hardening, while "
                      "the Linux binaries here can come from an independent native dependency or toolchain."),
    "rubygems": Ecosystem("RubyGems", GROUPS[0], "Publisher platform-gem CI, user at install for source gems",
                         "RubyGems project lifetime downloads",
                         "Publishers compile platform gems, often in rake-compiler-dock. Generic source gems "
                         "can compile on the user's machine with mkmf and the installed Ruby configuration. "
                         "The measured paths differ in canary and linker flags. Only prebuilt GNU-targeted gems "
                         "contribute to the table."),
    "homebrew": Ecosystem("Homebrew", GROUPS[1], "BrewTestBot bottle CI", "Homebrew/core 365-day installs",
                         "BrewTestBot builds bottles with formula and superenv settings. The measured superenv "
                         "probe gets canary and CET from its underlying Ubuntu GCC, with immediate binding split "
                         "by link mode. Package-level gaps persist when a bottle contains one weaker shared object."),
    "conda-forge": Ecosystem("conda-forge", GROUPS[1], "Feedstock recipes on central CI", "Anaconda Repocore cumulative channel downloads",
                            "Compiler activation injects stack protector, FORTIFY and full-RELRO flags into "
                            "feedstock builds. Recipes can override the environment or repackage binaries. "
                            "Rust and Go link defaults also differ. Full RELRO is widespread while checked-import "
                            "and CET evidence remains uneven."),
    "debian": Ecosystem("Debian", GROUPS[2], "Debian Bookworm build farm", "Debian Popcon by_inst",
                       "Debian's dpkg profile adds stack protection and FORTIFY to the measured Bookworm build. "
                       "The probe retains lazy binding and lacks CET notes, consistent with stronger canary "
                       "coverage than full RELRO or CET in the package sample."),
    "ubuntu": Ecosystem("Ubuntu", GROUPS[2], "Ubuntu Noble Launchpad", "Ubuntu Popcon by_inst, archived 2022-06-27",
                       "Noble's measured GCC and dpkg path supply canary and CET markers. Executables receive "
                       "immediate binding by default, while the shared link remains lazy. The historical "
                       "popularity proxy predates Noble."),
    "fedora": Ecosystem("Fedora", GROUPS[2], "Fedora 45 Koji/rpmbuild", "Fedora metadata direct reverse-dependency proxy",
                       "The measured RPM profile adds stack protection, FORTIFY, immediate binding and CET "
                       "beyond plain GCC. The package rates include mixed languages, recipes and payloads. "
                       "One file without a marker lowers the package rollup."),
    "alpine": Ecosystem("Alpine (musl)", GROUPS[2], "Alpine v3.25 abuild farm", "Alpine APKINDEX direct reverse-dependency proxy",
                       "The abuild farm targets musl. The measured compiler uses strong stack protection, "
                       "immediate binding and inline fortification. The musl import markers are useful context "
                       "for that ABI and are shown in a separate musl row."),
}


def artifact_key(row, name_key):
    return row[name_key], row["version"], row["artifact"]


def groups_of(rows, deduplicate):
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        if deduplicate:
            key = row["package"], row["sha256"]
            if key in seen:
                continue
            seen.add(key)
        groups[row["package"]].append(row)
    return groups


def fraction(present, total, weights):
    return ((len(present), len(total)),
            (sum(weights[name] for name in present), sum(weights[name] for name in total)))


def measure(groups, weights, field, expected, reduction):
    predicate = any if reduction == "any" else all
    matches = {name for name, rows in groups.items()
               if predicate(row[field] == expected for row in rows)}
    if reduction == "missing":
        matches = groups.keys() - matches
    return fraction(matches, groups, weights)


def metrics(groups, weights):
    return {name: measure(groups, weights, field, expected,
                          "missing" if missing else "any" if field == "fortify_status" else "all")
            for name, (_, field, expected, missing) in FIELDS.items()}


def alternate_language(row):
    path = Path(row["path"])
    if (path.name.startswith("libHS") and not path.name.startswith("libHSrts-")
            and ("ghc" in path.name or "ghc" in str(path.parent))):
        return "Haskell, GHC libHS soname/path"
    if any(comment.startswith("GHC ") for comment in row["compiler_comments"]):
        return "Haskell, GHC .comment"
    if row["package"].startswith("ghc-") and any(lib.startswith("libHS") for lib in row["needed"]):
        return "Haskell, GHC executable and libHS dependency"
    if re.match(r"ghc-iserv(?:-prof|-dyn)?-ghc-\d", path.name):
        return "Haskell, GHC interpreter executable"
    if row["ecosystem"] == "fedora" and row["package"] == "cargo" and path.name == "cargo":
        return "Rust, Cargo built from the Fedora rust source RPM"
    if row["package"] in {"librsvg2", "librsvg2-2"} and path.name.startswith("librsvg-2.so."):
        return "Rust, librsvg upstream and matching shared library"
    if "/cryptography/hazmat/bindings/" in row["path"] and path.name.startswith("_rust."):
        return "Rust, cryptography Rust extension path"
    detected = set(aggregate.languages(row)) & {"go", "rust", "zig", "fortran"}
    if detected:
        return f"Scanner language evidence: {', '.join(sorted(detected))}"
    return None


def identified_cpp(row):
    evidence = alternate_language(row)
    return "c_cpp" in aggregate.languages(row) and evidence in {None, "Scanner language evidence: fortran"}


def canary_comparison(groups, baseline, weights):
    cpp = {name: selected for name, files in groups.items()
           if (selected := [row for row in files if identified_cpp(row)])}
    eligible = [row for files in cpp.values() for row in files]
    candidates = [row for row in eligible
                  if row["fortifiable_imports"] or (row["function_count"] or 0) >= 20]
    return {
        "any_baseline": measure(baseline, weights, "canary", True, "missing"),
        "any_cpp": measure(cpp, weights, "canary", True, "missing"),
        "all_cpp": measure(cpp, weights, "canary", False, "all"),
        "binary_cpp": (sum(not row["canary"] for row in eligible), len(eligible)),
        "binary_candidate": (sum(not row["canary"] for row in candidates), len(candidates)),
    }


def new_headline(row, key, family):
    if row["format"] != "elf" or row["parse_error"] or row["machine"] != "EM_X86_64" or row["elf_type"] not in {"DYN", "EXEC"}:
        return False
    if key in TARGET_ECOSYSTEMS:
        return ruby_brew_headline(row, key)
    platform = f"x86-64 Linux {family}"
    return row["platform"] in {platform, f"{platform} (package target)"}


def new_input(data, key, family="glibc"):
    parent = data / "results" / "eco" / key
    manifest_path = data / "manifests" / "eco" / f"{key}.jsonl"
    manifest = aggregate.read_jsonl(manifest_path)
    if key in ZIP_ECOSYSTEMS:
        ranking = [row for row in aggregate.read_jsonl(manifest_path.with_stem(key + "_candidates")) if row["selected"]]
    elif key in TARGET_ECOSYSTEMS:
        ranking = aggregate.read_jsonl(parent / "inventory.jsonl")
    else:
        ranking = manifest
    weights = {row["name"]: row["popularity"] for row in ranking}
    if len(weights) != len(ranking):
        raise ValueError(f"{key} ranking contains repeated package identities")
    index = {artifact_key(row, "name"): row for row in manifest}
    binaries = aggregate.read_jsonl(parent / "elf.jsonl")
    unmatched = {artifact_key(row, "package") for row in binaries} - index.keys()
    if unmatched or len(index) != len(manifest):
        raise ValueError(f"{key} manifest disagrees with binary identities, {len(unmatched)} missing")
    groups = groups_of((row for row in binaries if new_headline(row, key, family)), key in ZIP_ECOSYSTEMS)
    return groups, weights, index, len(ranking)


def report_rates(path, family):
    document = path.read_text(encoding="utf-8")
    heading = re.search(rf"^## x86-64 Linux {family}[^\n]*\n", document, re.M)
    if not heading:
        raise ValueError(f"Missing {family} results in {path}")
    text = document[heading.end():].split("\n## ", 1)[0]
    results = {}
    columns = []
    table_name = ""
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        parts = [part.strip() for part in line.strip("|").split("|")]
        if parts[0] in {"Protection", "Property", "Gap"}:
            table_name = parts[0]
            package_column = next(i for i, part in enumerate(parts) if re.match(r"Packages|Affected eligible", part))
            columns = [package_column, parts.index("Popularity weight")]
            continue
        if not columns or len(parts) <= max(columns) or not re.search(r"\d\s*/\s*\d", line):
            continue
        values = []
        for column in columns:
            pair = re.match(r"([\d,]+)\s*/\s*([\d,]+)", parts[column])
            values.append(tuple(int(value.replace(",", "")) for value in pair.groups()))
        results[table_name, parts[0]] = tuple(values)
    return results


def reconcile(path, family, groups, weights, target):
    source = report_rates(path, family)
    differences = []
    for original, field, expected, missing in FIELDS.values():
        table = "Property" if target else "Protection"
        reduction = "any" if target or field == "fortify_status" else "all"
        observed = measure(groups, weights, field, expected, reduction)
        published = source[table, original]
        if observed != published:
            differences.append((original, observed, published))
    if target:
        for title, field, expected in (("At least one file without canary evidence", "canary", True),
                                       ("At least one file without full RELRO", "relro", "full")):
            observed = measure(groups, weights, field, expected, "missing")
            published = source["Gap", title]
            if observed != published:
                differences.append((title, observed, published))
    return differences


def frozen_inputs(data):
    frozen = aggregate.read_jsonl(data / "results" / "packages.jsonl")
    frozen_by_key = {aggregate.project_key(row): row for row in frozen}
    packages, _, _, views, _, _, _ = aggregate.gather(data)
    if frozen_by_key != {aggregate.project_key(row): row for row in packages}:
        raise ValueError("Frozen package rows disagree with the recalculated inputs")
    for key in ("pypi", "npm"):
        sample = [row for row in frozen if row["ecosystem"] == key]
        weights = {row["name"]: row["downloads"] for row in sample}
        groups = {
            name: [binary for binary in views[key, name]["headline"]
                   if binary["owner"] == "first_party" and binary["is_c_cpp"]]
            for name in (row["name"] for row in sample if row["any_c_cpp_binary"])
        }
        broad = {
            name: [binary for binary in views[key, name]["headline"] if binary["owner"] == "first_party"]
            for name in (row["name"] for row in sample if row["binary_count"])
        }
        for row in sample:
            if (row["c_cpp_binary_count"] != len(groups.get(row["name"], []))
                    or row["binary_count"] != len(broad.get(row["name"], []))):
                raise ValueError(f"Frozen binary counts disagree for {key}/{row['name']}")
        yield key, groups, weights, sample, broad


def collect(data, reports):
    results = {}
    references = {}
    for key, groups, weights, sample, broad in frozen_inputs(data):
        narrow = metrics(groups, weights)
        frozen_rates = metrics(broad, weights)
        raw = {row["name"]: row for row in sample if row["binary_count"]}
        for name in list(FIELDS)[2:]:
            field, missing = FIELDS[name][1], FIELDS[name][3]
            rollup = "relro_full_all" if field == "relro" else f"{field}_all"
            expected = fraction({name for name, row in raw.items() if row[rollup] != missing}, raw, weights)
            if expected != frozen_rates[name]:
                raise ValueError(f"{key} {name} disagrees with frozen package rollups")
        rates = frozen_rates | {name: narrow[name] for name in list(FIELDS)[:2]}
        results[key] = {"sampled": len(sample), "headline": len(broad), "libc": "glibc", "rates": rates,
                        "canary_comparison": canary_comparison(broad, groups, weights)}
        references[key] = {"headline": len(groups), "rates": narrow}
    for key in (name for name in ECOSYSTEMS if name not in results):
        family = "musl" if key == "alpine" else "glibc"
        groups, weights, manifest, sample = new_input(data, key, family)
        path = reports / "eco" / f"{key}.md"
        differences = reconcile(path, family, groups, weights, key in TARGET_ECOSYSTEMS)
        results[key] = {"sampled": sample, "headline": len(groups), "libc": family, "rates": metrics(groups, weights),
                        "differences": differences, "canary_comparison": canary_comparison(groups, groups, weights)}
        if key in TARGET_ECOSYSTEMS:
            results[key]["source_rates"] = {
                name: measure(groups, weights, field, expected, "any")
                for name, (_, field, expected, _) in FIELDS.items()
            }
        if key == "alpine":
            glibc, _, _, _ = new_input(data, key)
            references[key] = {"headline": len(glibc), "differences": reconcile(path, "glibc", glibc, weights, False)}
        if key in {"fedora", "debian", "ubuntu"}:
            references[key] = distro_mix(key, groups, weights, manifest)
    return results, references


def distro_mix(key, groups, weights, manifest):
    packages = {row["name"]: row for row in manifest.values()}
    languages = {name: {tag for binary in binaries for tag in aggregate.languages(binary)}
                 for name, binaries in groups.items()}
    go = {name for name, tags in languages.items() if "go" in tags}
    rust = {name for name, tags in languages.items() if "rust" in tags}
    rust |= {name for name, binaries in groups.items() if any(
        (alternate_language(binary) or "").startswith("Rust,") for binary in binaries
    )}
    if key == "fedora":
        rust |= {name for name in groups if re.match(r"rust-\d", packages[name]["build"].get("source", ""))}
    ghc = {name for name, binaries in groups.items() if any(
        (alternate_language(binary) or "").startswith("Haskell") for binary in binaries
    )}
    gaps = {name for name, binaries in groups.items() if any(not binary["canary"] for binary in binaries)}
    rest = groups.keys() - ghc
    leaders = sorted(gaps, key=lambda name: (-weights[name], name))[:10]
    return {
        "total": len(groups), "go": len(go), "rust": len(rust), "go_or_rust": len(go | rust),
        "go_names": sorted(go), "rust_names": sorted(rust),
        "ghc": len(ghc), "ghc_gaps": len(ghc & gaps), "all_gaps": len(gaps),
        "ghc_gaps_weight": fraction(ghc & gaps, groups, weights)[1],
        "weights": sum(weights[name] for name in groups),
        "without_ghc": fraction(gaps & rest, rest, weights),
        "ghc_duplicate_packages": count_cross_package_duplicates(groups, ghc),
        "leaders": [(name, weights[name], sum(not binary["canary"] for binary in groups[name]), len(groups[name]),
                     min(binary["path"] for binary in groups[name] if not binary["canary"])) for name in leaders],
    }


def count_cross_package_duplicates(groups, names):
    identities = defaultdict(set)
    for name in names:
        for row in groups[name]:
            identities[row["sha256"]].add(name)
    return len(set().union(*(shared for shared in identities.values() if len(shared) > 1)))


def format_pair(value):
    return aggregate.rate(*value)


def comparison_table(results, column):
    return aggregate.table(("Ecosystem", "Compiler operator", "Headline/sample", "Popularity source", *FIELDS), (
        (eco.name, eco.compiler, aggregate.rate(row["headline"], row["sampled"]), eco.popularity,
         *(format_pair(row["rates"][name][column]) for name in FIELDS))
        for key, eco in ECOSYSTEMS.items() for row in [results[key]]
    ))


def grouped_rates(results):
    for group in GROUPS:
        rows = [results[key] for key, eco in ECOSYSTEMS.items() if eco.group == group
                and results[key]["headline"] and results[key]["libc"] == "glibc"]
        yield group, len(rows), {
            name: tuple(map(sum, zip(*(row["rates"][name][0] for row in rows)))) if rows else (0, 0)
            for name in FIELDS
        }


def readelf_properties(path):
    from scan import CANARY, FORTIFIABLE, FORTIFY_OTHER, fortified_imports

    command = sandbox_command(path, "readelf", ("-W", "-h", "-l", "-d", "-s", "-n", "-V"))
    text = subprocess.check_output(command, text=True, errors="replace", timeout=90)
    if not (re.search(r"Class:\s+ELF64", text) and re.search(r"Type:\s+(DYN|EXEC)\b", text)
            and "Advanced Micro Devices X86-64" in text):
        raise ValueError("readelf did not find a loadable x86-64 ELF")
    symbols, imports = set(), set()
    dynamic = False
    for line in text.splitlines():
        if line.startswith("Symbol table "):
            dynamic = "'.dynsym'" in line
        match = re.match(r"\s*\d+:\s+\S+\s+\S+\s+(FUNC|NOTYPE|IFUNC|OBJECT|TLS|SECTION|FILE|COMMON|<OS specific>: \d+)"
                         r"\s+\S+\s+\S+\s+(\S+)\s+(\S+)", line)
        if match:
            kind, section, raw_name = match.groups()
            name = raw_name.split("@", 1)[0]
            symbols.add(name)
            if dynamic and section == "UND" and (kind in {"FUNC", "NOTYPE", "IFUNC"} or kind.startswith("<OS")):
                imports.add(name)
    checked = set(fortified_imports(imports)) | (imports & FORTIFY_OTHER)
    plain = imports & FORTIFIABLE
    fortify = ("partial" if plain else "fortified") if checked else ("unfortified" if plain else "not_applicable")
    lines = text.splitlines()
    now = any(re.search(r"\(BIND_NOW\)|\(FLAGS\).*\bBIND_NOW\b|\(FLAGS_1\).*\bNOW\b", line) for line in lines)
    relro = ("full" if now else "partial") if any(line.strip().startswith("GNU_RELRO ") for line in lines) else "none"
    stacks = [line.split()[6:-1] for line in lines if line.strip().startswith("GNU_STACK ")]
    features = [line.split("x86 feature:", 1)[1] for line in lines if "x86 feature:" in line]
    glibc = "direct" if re.search(r"\[(?:libc\.so\.6|[^\]]*ld-linux[^\]]*)\]|Name: GLIBC_[0-9]", text) else "target"
    if re.search(r"\[[^\]]*(?:ld-musl|libc\.musl)[^\]]*\]", text, re.I):
        raise ValueError("readelf identified musl")
    return {
        "canary": bool(symbols & CANARY), "fortify_status": fortify, "relro": relro, "bind_now": now,
        "nx": bool(stacks) and not any("E" in "".join(flags) for flags in stacks),
        "cet_ibt": bool(features) and all(re.search(r"\bIBT\b", item) for item in features),
        "cet_shstk": bool(features) and all(re.search(r"\bSHSTK\b", item) for item in features),
    }, glibc


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def audit_package(key, members, manifest, data):
    from eco.archives import check_space, download_artifact, extract
    from eco.jvm_dotnet_archives import extract_native, stream_archive

    fields = {field for _, field, _, _ in FIELDS.values()}
    by_artifact = defaultdict(list)
    for member in members:
        by_artifact[artifact_key(member, "package")].append(member)
    observations = []
    for artifact_id, binaries in by_artifact.items():
        check_space(data)
        artifact = manifest[artifact_id]
        with tempfile.TemporaryDirectory(prefix="compare-readelf-", dir=data / "tmp") as directory:
            work = Path(directory)
            archive = work / "archive"
            payload = work / "payload"
            if key in ZIP_ECOSYSTEMS:
                if not artifact["url"].startswith("https://repo.maven.apache.org/maven2/"):
                    raise ValueError("Unexpected Maven archive host")
                stream_archive(artifact["url"], archive, artifact["size"], artifact["sha256"])
                with zipfile.ZipFile(archive) as zip_file:
                    for binary in binaries:
                        if not extract_native(zip_file, payload, only=binary["path"]):
                            raise ValueError(f"Fresh ZIP lacks {binary['path']}")
            else:
                downloaded_sha256 = download_artifact(artifact, archive)
                if downloaded_sha256 != artifact["archive_sha256"]:
                    raise ValueError("Artifact SHA-256 disagrees with the scan manifest")
                extract(artifact, archive, payload, data)
            for binary in binaries:
                path = payload / binary["path"]
                if digest(path) != binary["sha256"]:
                    raise ValueError(f"Member SHA-256 differs for {binary['path']}")
                readelf, glibc = readelf_properties(path)
                differences = {field: (binary[field], readelf[field]) for field in sorted(fields)
                               if binary[field] != readelf[field]}
                observations.append((binary["path"], readelf, glibc, differences))
    return observations


def fresh_audit(data):
    from fetchlib import HTTPStatus, MIN_FREE
    from shutil import disk_usage

    randomizer = random.Random(AUDIT_SEED)
    records = []
    fields = [field for _, field, _, _ in FIELDS.values()]
    for key in AUDIT_ECOSYSTEMS:
        groups, _, manifest, _ = new_input(data, key)
        pool = sorted(name for name, members in groups.items()
                      if all(manifest[artifact_key(row, "package")]["size"] <= AUDIT_SIZE_LIMIT for row in members))
        for name in randomizer.sample(pool, 5):
            if disk_usage(data).free < MIN_FREE:
                raise RuntimeError("Stopping because the data filesystem has less than 50 GB free")
            members = groups[name]
            print(f"readelf {key}/{name}, {len(members)} files", file=sys.stderr, flush=True)
            try:
                observations = audit_package(key, members, manifest, data)
                differences = [(path, found) for path, _, _, found in observations if found]
                direct = sum(glibc == "direct" for _, _, glibc, _ in observations)
                rollup = []
                for field in fields:
                    flags = [properties[field] for _, properties, _, _ in observations]
                    if field in {"fortify_status", "relro"}:
                        order = aggregate.FORTIFY if field == "fortify_status" else aggregate.RELRO
                        if field == "fortify_status":
                            applicable = [flag for flag in flags if flag != "not_applicable"]
                            flags = applicable or flags
                        rollup.append(max(flags, key=order.index))
                    else:
                        rollup.append(aggregate.rate(sum(flags), len(flags)))
                records.append((key, name, members[0]["version"], len(members), direct, len(pool), rollup, differences, None))
            except (OSError, ValueError, HTTPStatus, http.client.HTTPException, subprocess.SubprocessError) as error:
                records.append((key, name, members[0]["version"], len(members), 0, len(pool), [], [], str(error)))
    total = len(records)
    successful = sum(error is None and not differences for *_, differences, error in records)
    files = sum(count for _, _, _, count, _, _, _, _, error in records if error is None)
    matching = files - sum(len(differences) for *_, differences, _ in records)
    text = (f"GNU readelf matched all seven scanner fields for {aggregate.rate(matching, files)} inspected ELF files "
            f"and agreed with the scan rollups for {aggregate.rate(successful, total)} selected packages. "
            f"Used `readelf -W -h -l -d -s -n -V` after verifying each archive and member SHA-256. "
            f"Each ecosystem contributed five random projects from an alphabetically sorted pool using "
            f"`random.Random({AUDIT_SEED})`. Eligible projects had all contributing archives at or below "
            f"{AUDIT_SIZE_LIMIT // 1_000_000} MB each. Every distinct headline file for each project was checked. "
            "Boolean cells show files carrying the marker. FORTIFY and RELRO show the weakest applicable status.\n\n")
    text += aggregate.table(
        ("Ecosystem", "Package", "Version", "Files", "Direct glibc evidence", "Canary", "FORTIFY", "RELRO",
         "BIND_NOW", "NX", "IBT", "SHSTK", "Disagreements"),
        ((ECOSYSTEMS[key].name, name, version, count, aggregate.rate(direct, count) if error is None else "—",
          *(rollup or ["—"] * len(fields)), error or (str(differences) if differences else "None"))
         for key, name, version, count, direct, _, rollup, differences, error in records),
    )
    pools = {key: pool for key, _, _, _, _, pool, _, _, _ in records}
    text += "Drawn from " + ", ".join(f"{aggregate.rate(5, size)} eligible {ECOSYSTEMS[key].name} projects"
                                     for key, size in pools.items()) + ".\n"
    return text, successful == total


def audit_section(data, path, refresh):
    fingerprint = hashlib.sha256()
    for key in AUDIT_ECOSYSTEMS:
        for source in (data / "manifests" / "eco" / f"{key}.jsonl", data / "results" / "eco" / key / "elf.jsonl"):
            fingerprint.update(digest(source).encode("ascii"))
    marker = f"<!-- compare-readelf {fingerprint.hexdigest()} -->"
    old = path.read_text(encoding="utf-8").partition(marker)[2] if path.is_file() else ""
    if refresh:
        text, success = fresh_audit(data)
    else:
        text, success = old.lstrip() or "No fresh-download audit recorded for these inputs.\n", True
    return f"## Fresh-download audit\n\n{marker}\n\n{text}", success


def sandbox_command(path, program, options):
    return [
        "bwrap", "--unshare-all", "--die-with-parent", "--clearenv", "--setenv", "LC_ALL", "C",
        "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib", "--ro-bind", "/lib64", "/lib64",
        "--ro-bind", str(path), "/binary", f"/usr/bin/{program}", *options, "/binary",
    ]


STACK_ARGUMENTS = {
    "fgets": {"rdi"}, "fread": {"rdi"}, "getcwd": {"rdi"}, "gethostname": {"rdi"},
    "getaddrinfo": {"rcx"}, "localtime_r": {"rsi"}, "read": {"rsi"}, "pread": {"rsi"},
    "readlink": {"rsi"}, "readlinkat": {"rdx"}, "realpath": {"rsi"}, "recv": {"rsi"},
    "snprintf": {"rdi"}, "sprintf": {"rdi"}, "vsnprintf": {"rdi"}, "sscanf": {"rdx", "rcx", "r8", "r9"},
    "stat": {"rsi"}, "fstat": {"rsi"}, "lstat": {"rsi"}, "gettimeofday": {"rdi"},
    "memcpy": {"rdi", "rsi"}, "memmove": {"rdi", "rsi"}, "memset": {"rdi"},
    "strcpy": {"rdi", "rsi"}, "strncpy": {"rdi", "rsi"},
}
REGISTER_FAMILIES = {
    "rdi": ("rdi", "edi", "di", "dil"), "rsi": ("rsi", "esi", "si", "sil"),
    "rdx": ("rdx", "edx", "dx", "dl", "dh"), "rcx": ("rcx", "ecx", "cx", "cl", "ch"),
    "r8": ("r8", "r8d", "r8w", "r8b"), "r9": ("r9", "r9d", "r9w", "r9b"),
}
ARGUMENT_REGISTERS = {f"%{alias}": base for base, aliases in REGISTER_FAMILIES.items() for alias in aliases}


def disassemble_canary(path, row):
    from elftools.elf.elffile import ELFFile

    with path.open("rb") as stream:
        elf = ELFFile(stream)
        debug_info = elf.get_section_by_name(".debug_info") or elf.get_section_by_name(".zdebug_info")
        ext = elf.get_section_by_name(".dynstr")
        if ext and b"mono_aot_file_info" in ext.data():
            return "b", "Mono AOT image, mono_aot_file_info in .dynstr"
        if debug_info and debug_info["sh_size"] < 5_000_000:
            debug = subprocess.check_output(sandbox_command(
                path, "readelf", ("-W", "--debug-dump=info", "--dwarf-depth=1")
            ), text=True, errors="replace", stderr=subprocess.DEVNULL, timeout=40)
            producers = [line for line in debug.splitlines() if "DW_AT_producer" in line]
            disabled = re.compile(r"(?:^|\s)-fno-stack-protector(?:\s|$)")
            if any(disabled.search(line) for line in producers):
                return "c", "DW_AT_producer records -fno-stack-protector in a compilation unit"

    section = ""
    function = ""
    frame = False
    args = {}
    clue = None
    addresses = 0
    instructions = 0
    guards = 0
    complete = True
    command = sandbox_command(path, "objdump", ("-d", "--no-show-raw-insn"))
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, errors="replace") as process:
        def stop():
            if process.poll() is None:
                process.kill()
        timer = threading.Timer(36, stop)
        timer.start()
        try:
            for line in process.stdout:
                if header := re.match(r"Disassembly of section (.*):", line):
                    section = header[1]
                    continue
                if section.startswith(".plt") or section in {".init", ".fini"}:
                    continue
                if label := re.match(r"\s*[\da-f]+ <([^>]+)>:", line):
                    function = label[1]
                    args.clear()
                    frame = False
                    continue
                op = re.match(r"\s*([\da-f]+):\s+([a-z][a-z0-9_.]*)\s*(.*)", line)
                if not op:
                    continue
                loc, mnemonic, operands = op.groups()
                instructions += 1
                if instructions > 500_000:
                    complete = False
                    process.kill()
                    break
                if "%fs:0x28" in operands:
                    guards += 1
                if mnemonic.startswith("mov") and re.match(r"%rsp,\s*%rbp(?:\s|$)", operands):
                    frame = True
                stack_base = r"%rsp|%rbp" if frame else r"%rsp"
                stack_ref = re.search(rf"\((?:{stack_base})([,)]).*", operands)
                destination = operands.split("#", 1)[0].rsplit(",", 1)[-1].strip()
                address = mnemonic.startswith("lea") and stack_ref and destination != "%rsp"
                indexed = stack_ref and stack_ref[1] == ","
                direct = (mnemonic.startswith("mov") and destination not in {"%rsp", "%rbp"}
                          and bool(re.match(rf"^(?:{stack_base}),\s*%r", operands))
                          and (frame or function not in {"_start", ".text"}))
                addresses += bool(address or indexed or direct)
                if mnemonic.startswith(("call", "jmp")):
                    called = re.search(r"<([^<>]+)@(?:plt|GLIBC)[^<>]*>", operands)
                    if called and clue is None:
                        name = called[1]
                        arguments = {reg: addr for reg, addr in args.items() if reg in STACK_ARGUMENTS.get(name, ())
                                     and instructions - addr[0] <= 12}
                        if arguments:
                            reg, (_, lea) = next(iter(arguments.items()))
                            clue = f"{function or section} · stack address at 0x{lea} in %{reg}, {name} call at 0x{loc}"
                    args.clear()
                elif mnemonic.startswith(("j", "ret")):
                    args.clear()
                else:
                    if register := ARGUMENT_REGISTERS.get(destination):
                        args.pop(register, None)
                        if address or direct:
                            args[register] = instructions, loc
        finally:
            timer.cancel()
        complete = complete and process.wait() == 0
    if guards:
        return "u", f"{guards} FS:0x28 references in disassembly, symbol absence alone is inconclusive"
    if clue:
        return "c?", clue + f" ({instructions:,} decoded instructions)"
    if complete and not addresses:
        return "a", f"no local stack address or indexed stack access in {instructions:,} decoded instructions"
    return "u", (f"{addresses:,} stack-address or indexed-stack operations in {instructions:,} instructions, "
                 "no verified qualifying object" + ("" if complete else " (bounded disassembly)"))


def scan_canary_class(row):
    if language := alternate_language(row):
        return "b", language
    if any(re.search(r"(?:^|\s)-fno-stack-protector(?:\s|$)", flag) for flag in row["gcc_switches"]):
        return "c", ".GCC.command.line records -fno-stack-protector"
    return None


def copy_audit_member(stream, path, binary, budget):
    path.parent.mkdir(parents=True, exist_ok=True)
    with budget.writer(path) as write:
        left = binary["size"]
        while left:
            chunk = stream.read(min(1024**2, left))
            if not chunk:
                raise ValueError(f"Truncated binary member {binary['path']}")
            write(chunk)
            left -= len(chunk)
        if stream.read(1):
            raise ValueError(f"Oversized binary member {binary['path']}")


def unpack_canary_archive(key, artifact, archive, payload, candidates, data, budget):
    import tarfile
    from eco.archives import download_artifact, extract
    from eco.transport import download_artifact as download_bottle
    from fetchlib import HTTPStatus, download, member_path

    if key == "pypi":
        @contextmanager
        def writer():
            with budget.writer(archive) as write:
                yield write
        download(artifact["url"], "files.pythonhosted.org", artifact["size"], artifact["sha256"], writer)
        with zipfile.ZipFile(archive) as wheel:
            for path, binary in candidates.items():
                with wheel.open(path) as stream:
                    copy_audit_member(stream, payload / member_path(path), binary, budget)
    elif key == "homebrew":
        download_bottle(artifact, archive, budget)
        with tarfile.open(archive, "r|gz") as bottle:
            for member in bottle:
                if member.isfile() and member.name in candidates:
                    with bottle.extractfile(member) as stream:
                        copy_audit_member(stream, payload / member_path(member.name), candidates[member.name], budget)
    else:
        try:
            downloaded = download_artifact(artifact, archive)
        except HTTPStatus as exc:
            if key != "fedora" or exc.status != 404:
                raise
            source = artifact["build"]["source"].removesuffix(".src.rpm")
            name, version, release = source.rsplit("-", 2)
            url = f"https://kojipkgs.fedoraproject.org/packages/{name}/{version}/{release}/x86_64/{artifact['artifact']}"
            downloaded = download_artifact(artifact | {"url": url}, archive)
        if downloaded != artifact["archive_sha256"]:
            raise ValueError("Archive SHA-256 disagrees with the original manifest")
        extract(artifact, archive, payload, data)


def canary_case(key, name, members, artifacts, data, budget):
    from fetchlib import HTTPStatus, MIN_FREE

    observations = {}
    work = defaultdict(dict)
    for row in members:
        if known := scan_canary_class(row):
            observations[row["artifact"], row["path"]] = (*known, False)
        else:
            work[artifact_key(row, "package")][row["path"]] = row
    for identity, binaries in work.items():
        if disk_usage(data).free < MIN_FREE:
            raise RuntimeError("Stopping because the data filesystem has less than 50 GB free")
        try:
            with tempfile.TemporaryDirectory(prefix="compare-canary-", dir=data / "tmp") as directory:
                root = Path(directory)
                payload = root / "payload"
                unpack_canary_archive(key, artifacts[identity], root / "archive", payload, binaries, data, budget)
                for rel, row in binaries.items():
                    path = payload / rel
                    try:
                        if digest(path) != row["sha256"]:
                            raise ValueError("Member SHA-256 differs from the original scan")
                        category, evidence = disassemble_canary(path, row)
                        observations[row["artifact"], rel] = category, evidence, True
                    except (OSError, ValueError, subprocess.SubprocessError) as exc:
                        observations[row["artifact"], rel] = "u", f"Inspect error: {type(exc).__name__} {exc}", False
        except (OSError, ValueError, HTTPStatus, http.client.HTTPException) as exc:
            for rel, row in binaries.items():
                observations[row["artifact"], rel] = "u", f"Fetch/extract error: {type(exc).__name__} {exc}", False
    return key, name, members, observations


def canary_audit_records(data):
    from eco.transport import Budget

    packages, manifests, _, views, _, _, _ = aggregate.gather(data)
    frozen = {row["name"]: [
        binary for binary in views["pypi", row["name"]]["headline"]
        if binary["owner"] == "first_party" and binary["is_c_cpp"] and not binary["canary"]
    ] for row in packages if row["ecosystem"] == "pypi" and row["canary_all"] is False}
    budget = Budget()
    tasks = []
    pools = {}
    for key in ("fedora", "pypi", "conda-forge", "homebrew"):
        if key == "pypi":
            groups = frozen
            artifacts = {(item.package, item.version, item.filename): item.row | {"artifact": item.filename}
                         for item in manifests.values() if item.ecosystem == "pypi"}
        else:
            broad, _, artifacts, _ = new_input(data, key)
            groups = {name: missing for name, rows in broad.items() if (missing := [b for b in rows if not b["canary"]])}
        pools[key] = len(groups)
        names = sorted(groups)
        if key != "fedora":
            names = random.Random(CANARY_AUDIT_SEED).sample(names, 10)
        tasks.extend((key, name, groups[name], artifacts, data, budget) for name in names)
    def check(task):
        result = canary_case(*task)
        if result[0] != "fedora" or any(item[2] for item in result[3].values()):
            print(f"Canary audit {result[0]}/{result[1]} · {len(result[2])} files", file=sys.stderr, flush=True)
        return result
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(check, tasks)), pools


CANARY_CAUSES = {
    "a": "No visible qualifying stack use",
    "b": "Other language or runtime",
    "c": "Disabled by build evidence",
    "c?": "Missing guard at a likely eligible call",
    "u": "Unresolved",
}
GLIBC_SOURCE = ("https://kojipkgs.fedoraproject.org/packages/glibc/2.44/2.fc45/src/"
                "glibc-2.44-2.fc45.src.rpm")


def canary_audit_report(records, pools):
    text = (f"I audited every Fedora package contributing a canary miss and drew 10 packages separately from "
            f"each of the PyPI, conda-forge and Homebrew missing-canary lists using "
            f"`random.Random({CANARY_AUDIT_SEED})` on sorted names. I inspected all their missing headline "
            "files. Existing language evidence can classify a file directly. Other files were re-downloaded "
            "and verified against the manifest and ELF hashes before sandboxed `objdump -d --no-show-raw-insn`. "
            "The disassembly pass is bounded by 500,000 decoded instructions or 36 seconds per file. Scan-only "
            "rows and fresh byte checks are counted separately.\n\n")
    text += """- **a** means the executable code inspected shows no local stack address or indexed stack access. It covers stubs, dispatch helpers and data images. It is evidence about emitted code, with no claim about source arrays optimized away.
- **b** means positive evidence of Haskell, Rust, Go, Fortran or a managed/native-code runtime outside ordinary C/C++ instrumentation. Mixed objects can still contain C code.
- **c** requires evidence that a build disabled stack protection. **c?** means a stack address is passed to a known C routine using the matching ABI argument register and the image shows no ordinary guard access in the inspected code. This is evidence of a likely uninstrumented eligible operation. It does not identify the exact flag or rule responsible.
- **u** means the available evidence does not resolve a cause. A recorded symbol absence, a stack frame or an unknown language label alone cannot establish the build flags.

"""
    outcomes = defaultdict(Counter)
    packages = Counter()
    details = defaultdict(list)
    for key, name, members, observed in records:
        packages[key] += 1
        for row in members:
            artifact, path = row["artifact"], row["path"]
            code, evidence, fresh = observed[artifact, path]
            if artifact == "glibc-2.44-2.fc45.x86_64.rpm" and path == "usr/lib64/ld-linux-x86-64.so.2":
                code = "c"
                evidence += " · Matching Fedora source RPM elf/Makefile:162–168 elides protection for all rtld routines"
            outcomes[key][code] += 1
            outcomes[key]["fresh"] += fresh
            details[key].append((name, artifact, path, code, evidence, "yes" if fresh else "scan/source"))
    text += aggregate.table(("Ecosystem", "Packages audited / gap packages", "Fresh ELF checks", *CANARY_CAUSES),
                            ((ECOSYSTEMS[key].name, aggregate.rate(packages[key], pools[key]),
                              aggregate.rate(outcomes[key]["fresh"], len(files)),
                              *(aggregate.rate(outcomes[key][cause], len(files)) for cause in CANARY_CAUSES))
                             for key, files in details.items()))
    text += ("The Fedora glibc source RPM, SHA-256 "
             "`4fc86035b84047b31de4b4ab0e5faa1b79095cb0f95f99b120d3f386954e91c8`, "
             "configures strong SSP in `glibc.spec:1369`. The bundled source at `67dd5150c6` explicitly "
             "elides the flag for the loader in `elf/Makefile:162–168` via `Makeconfig:966–968`. "
             "The loader is a verified build exception within a package that opts into strong SSP. "
             f"[Fedora glibc source RPM]({GLIBC_SOURCE})\n\n")
    for key, files in details.items():
        text += f"<details>\n<summary>{ECOSYSTEMS[key].name} · every audited missing-canary ELF</summary>\n\n"
        text += aggregate.table(("Package", "Pinned artifact", "ELF path", "Class", "Evidence", "Fresh byte check"), files)
        text += "</details>\n\n"
    return text


def canary_audit_section(data, path, refresh):
    relevant = [data / "results" / file for file in ("packages.jsonl", "elf.jsonl")]
    relevant.append(data / "manifests" / "pypi.jsonl")
    for key in ("fedora", "conda-forge", "homebrew"):
        relevant.extend((data / "results" / "eco" / key / "elf.jsonl",
                         data / "manifests" / "eco" / f"{key}.jsonl"))
    fingerprint = hashlib.sha256("".join(map(digest, relevant)).encode("ascii")).hexdigest()
    marker = f"<!-- compare-canary-v1 {fingerprint} -->"
    previous = path.read_text(encoding="utf-8").partition(marker)[2] if path.is_file() else ""
    if refresh:
        text = canary_audit_report(*canary_audit_records(data))
    else:
        text = previous.partition("## Fresh-download audit")[0].strip()
    return ("## Classification of missing canaries\n\n" + marker + "\n\n"
            + (text.strip() or "No canary cause audit recorded for these inputs.") + "\n\n")


def change_pp(before, after):
    if not before[1] or not after[1]:
        return "—"
    return f"{100 * (after[0] / after[1] - before[0] / before[1]):+.2f} pp"


def canary_sensitivity(results):
    text = """## Canary sensitivity to language and package rules

“Any missing” is the original ecosystem result. “Any C/C++ missing” shifts to C/C++ identified by
scanner evidence after excluding known other-language payloads such as GHC libraries and Rust artifacts.
“All C/C++ missing” requires every identified C/C++ ELF in the package to lack the marker. Packages
with no identified C/C++ ELF have no vote. “Candidate binaries” counts identified C/C++ ELFs with
at least one FORTIFY-candidate import or at least 20 scanner function symbols. A function count can
include imported symbols and can shrink after stripping. These proxies do not establish that a function
has an instrumentable stack object. The narrow Debian and Ubuntu denominators reflect heavy stripping.

"""
    text += aggregate.table(("Ecosystem", "Any missing, original", "Any C/C++ missing", "All C/C++ missing",
                             "All vs original", "All vs any C/C++", "Missing C/C++ binaries",
                             "Missing candidate binaries", "Candidate vs all binary"), (
        (eco.name, format_pair(data["any_baseline"][0]), format_pair(data["any_cpp"][0]),
         format_pair(data["all_cpp"][0]), change_pp(data["any_baseline"][0], data["all_cpp"][0]),
         change_pp(data["any_cpp"][0], data["all_cpp"][0]),
         format_pair(data["binary_cpp"]), format_pair(data["binary_candidate"]),
         change_pp(data["binary_cpp"], data["binary_candidate"]))
        for key, eco in ECOSYSTEMS.items() for data in [results[key]["canary_comparison"]]
    ))
    text += aggregate.table(("Ecosystem", "Popularity · original any", "Popularity · any C/C++", "Popularity · all C/C++",
                             "All vs original"), (
        (eco.name, format_pair(data["any_baseline"][1]), format_pair(data["any_cpp"][1]),
         format_pair(data["all_cpp"][1]), change_pp(data["any_baseline"][1], data["all_cpp"][1]))
        for key, eco in ECOSYSTEMS.items() for data in [results[key]["canary_comparison"]]
    ))
    return text


def distro_audit(references):
    text = """## Distro sample and linker defaults

Fedora ranks packages by distinct in-repository direct reverse dependents from Everything and
updates metadata. The proxy resolves each named requirement to every provider, ignores
version constraints and allows noarch votes. Debian and Ubuntu rank Popcon installation
submissions across releases. Ubuntu uses a historical 2022-06-27 capture, predating Noble.
The package sets and popularity weights measure different things, so the distro comparison is
descriptive. Counts below use positive ELF scanner evidence and the matching Cargo/Rust RPM,
cryptography Rust extension path and librsvg library identity where available. Stripping can
hide other language evidence. A libc or C++ runtime dependency alone does not identify the
language of the main payload.
[Fedora sampling](eco/fedora.md) · [Debian sampling](eco/debian.md) · [Ubuntu sampling](eco/ubuntu.md) ·
[librsvg](https://gitlab.gnome.org/GNOME/librsvg)

"""
    text += aggregate.table(("Distro", "Go evidence", "Rust evidence", "Go or Rust", "GHC evidence",
                             "GHC packages among canary misses", "Canary missing after removing GHC packages"), (
        (ECOSYSTEMS[key].name, *(aggregate.rate(data[field], data["total"]) for field in ("go", "rust", "go_or_rust", "ghc")),
         aggregate.rate(data["ghc_gaps"], data["all_gaps"]), format_pair(data["without_ghc"][0]))
        for key in ("debian", "ubuntu", "fedora") for data in [references[key]]
    ))
    fedora = references["fedora"]
    text += ("Fedora's Rust-bearing packages are " + ", ".join(f"`{name}`" for name in fedora["rust_names"])
             + ". No Fedora headline binary had a verified Go marker.\n\n")
    text += (f"In Fedora, {aggregate.rate(fedora['ghc_duplicate_packages'], fedora['ghc'])} GHC-bearing package names share "
             "a byte-identical headline ELF with another GHC-bearing name. The census weights these as distinct RPM "
             f"packages. GHC-bearing misses account for {format_pair(fedora['ghc_gaps_weight'])} of Fedora headline popularity. "
             "This concentration explains much of the headline Fedora–Debian difference. The flag audit below distinguishes "
             "it from packages that only miss markers in helpers or that omit protection in a build path. "
             "[Fedora toolchain probe](toolchain-matrix.md)\n\n")
    text += ("The Fedora packages below carry the largest proxy weights among packages with at least one canary "
             "miss. The classification section lists every contributing package and binary.\n\n")
    text += aggregate.table(("Fedora package", "Reverse-dependency votes / headline total", "ELF files missing a canary",
                             "Example ELF path"), (
        (name, aggregate.rate(weight, fedora["weights"]), aggregate.rate(missing, total), path)
        for name, weight, missing, total, path in fedora["leaders"]
    ))
    text += """Debian Bookworm's `dpkg-buildflags` enables `relro` by default and leaves `bindnow` off.
The Bookworm probe has `PT_GNU_RELRO` with lazy binding. Ubuntu Noble's package profile also
leaves the bindnow feature off, as confirmed on this Noble host by `dpkg-buildflags --query-features hardening`
and `--get LDFLAGS`. Adding `DEB_BUILD_MAINT_OPTIONS=hardening=+bindnow` appends `-Wl,-z,now`.
The measured Ubuntu GCC driver supplies immediate binding for executables itself. The default
shared-object link in the probe remains lazy. These policies are consistent with Debian's
104/299 and Ubuntu's 79/299 partial-RELRO package rollups. Each also has 1/299 with no RELRO.
[Debian dpkg-buildflags](https://manpages.debian.org/bookworm/dpkg-dev/dpkg-buildflags.1.en.html#bindnow) ·
[Ubuntu dpkg-buildflags](https://manpages.ubuntu.com/manpages/noble/en/man1/dpkg-buildflags.1.html) ·
[Measured compiler and package profiles](toolchain-matrix.md) · [Debian rates](eco/debian.md) · [Ubuntu rates](eco/ubuntu.md)

"""
    return text


def comparison_report(results, references):
    text = """# Native hardening across ecosystems

From `pipeline/`, regenerate this report with
`TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I compare.py`.
Add `--jsonl` for one machine-readable row per ecosystem, `--audit` for the readelf spot checks,
or `--canary-audit` to repeat the missing-marker classification and fresh inspection.
Regenerate the charts with `TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I charts.py`.

[Protection gaps by build model](charts/ecosystem-hardening-gaps.svg) ·
[Canary eligibility comparison](charts/ecosystem-canary-sensitivity.svg) ·
[Who runs the compiler](charts/ecosystem-compiler-ownership.svg)

## Package-weighted headline

The headline covers successfully parsed, loadable x86-64 Linux ELF. It uses glibc except in the
explicit Alpine musl row. PyPI and npm use the frozen first-party C/C++ scope for canary and
FORTIFY and all first-party languages for linker markers. Other rows retain the published
ELF scope, including explicit libc evidence and the target inference where the source study
used it. The language-restricted sensitivity analysis follows the headline tables.

Canary, full RELRO, BIND_NOW and NX gaps count a package if any eligible binary lacks the marker.
FORTIFY counts a package with an unfortified file (candidate unchecked imports and no checked import).
Packages with only inapplicable files stay in the denominator. A partial file alone does
not count as unfortified. Each CET column requires every eligible binary to carry its GNU
property marker. Missing markers are binary evidence and can reflect the language,
optimization, inlining, stripping or a function that did not need protection.
[Scanner semantics](scanner.md)

Headline/sample compares packages with eligible linkable ELF to the original screening frame
or native sample. Each metric displays its own denominator.
The PyPI and npm sample counts are distinct scanned projects. The Maven and NuGet counts are
screened coordinates or IDs. The RubyGems and Homebrew counts are ranked projects. The conda-forge
and distro counts are sampled native packages.

"""
    text += comparison_table(results, 0)
    text += """## Popularity-weighted headline

Each headline package contributes its full recorded popularity once per metric. The counts
in each denominator sum the eligible packages' weights within that ecosystem. Download,
install and dependency proxies differ in units, time windows and platform reach. Among
Maven projects, unavailable dependent counts contributed zero as in the source study.

"""
    text += comparison_table(results, 1)

    text += """## Grouped by who runs the compiler

These descriptive rates pool packages within each group. Each eligible package gets one vote.
Popularity totals use incompatible units across ecosystems. The group differences combine
build practices with language, package format and sample design. The distro band in the chart
spans the observed minimum and maximum of the eligible glibc distro rates for each metric.

"""
    text += aggregate.table(("Build model", "Ecosystems with headline/sample", *FIELDS), (
        (group, aggregate.rate(size, sum(eco.group == group for eco in ECOSYSTEMS.values())),
         *(format_pair(values[name]) for name in FIELDS))
        for group, size, values in grouped_rates(results)
    ))
    text += "## How the build models affect the markers\n\n"
    for key, eco in ECOSYSTEMS.items():
        source = {"pypi": "numbers.md", "npm": "npm_sample.md"}.get(key, f"eco/{key}.md")
        text += f"**{eco.name}.** {eco.explanation} [Census]({source}) · [Toolchain matrix](toolchain-matrix.md)"
        if key in {"pypi", "npm", "conda-forge"}:
            text += " · [Measured build defaults](defaults.md)"
        text += "\n\n"

    text += "## Reconciliation with the source reports\n\n"
    differences = [(key, *difference) for key in ECOSYSTEMS if key not in {"pypi", "npm"}
                   for difference in results[key]["differences"]]
    differences.extend(("alpine", *difference) for difference in references["alpine"]["differences"])
    if differences:
        text += aggregate.table(("Ecosystem", "Source metric", "Recomputed package", "Published package",
                                 "Recomputed popularity", "Published popularity"), (
            (ECOSYSTEMS[key].name, metric, format_pair(recomputed[0]), format_pair(published[0]),
             format_pair(recomputed[1]), format_pair(published[1]))
            for key, metric, recomputed, published in differences
        ))
    else:
        text += ("The original package and popularity definitions reproduce the headline numerators and "
                 "denominators for 9/9 new ecosystem reports, including Alpine's musl table. "
                 "The scope and aggregation differences below change some comparison rates.\n\n")

    text += ("Homebrew and RubyGems count any file with evidence in most source protection rows. "
             "Their published canary and full-RELRO gap rows already count any missing file. "
             "The comparison applies that same gap rule to NX and BIND_NOW and requires every "
             "file for CET. The following rows quantify where that changes the result. "
             "[Homebrew source](eco/homebrew.md) · [RubyGems source](eco/rubygems.md)\n\n")
    table_rows = []
    for key in ("rubygems", "homebrew"):
        row = results[key]
        for name in ("BIND_NOW missing", "NX missing", "CET IBT present", "CET SHSTK present"):
            comparison = row["rates"][name]
            source = row["source_rates"][name]
            derived = tuple((total - count, total) if name.endswith("missing") else (count, total)
                            for count, total in source)
            if comparison != derived:
                table_rows.append((ECOSYSTEMS[key].name, name, format_pair(source[0]), format_pair(source[1]),
                                   format_pair(comparison[0]), format_pair(comparison[1])))
    text += aggregate.table(("Ecosystem", "Comparison metric", "Source packages with any marker",
                             "Source popularity with any marker", "Comparison packages", "Comparison popularity"),
                            table_rows)

    text += ("The earlier comparison mistakenly carried the C/C++ eligibility rule into all linker metrics. "
             "The narrower shares are valid for that slice. The headline now uses all first-party loadable ELF "
             "for linker markers, as in the frozen census. Full RELRO missing means "
             "`relro_full_all == false` and includes both partial and absent RELRO. I checked package and "
             "popularity numerators for all five linker measures against the frozen rollups. "
             "[Frozen census](numbers.md)\n\n")
    text += aggregate.table(("Ecosystem", "Earlier C/C++ full RELRO missing",
                             "Corrected full RELRO missing", "Corrected download weight"), (
        (ECOSYSTEMS[key].name, format_pair(references[key]["rates"]["Full RELRO missing"][0]),
         *(format_pair(value) for value in results[key]["rates"]["Full RELRO missing"]))
        for key in ("pypi", "npm")
    ))
    text += ("Alpine has 0/300 sampled packages in the glibc slice. All 300/300 sampled packages have "
             "musl headline ELF. Its table row is excluded from the pooled glibc rates and the distro control "
             "band. Inline checks can leave ordinary imports, so the musl FORTIFY marker does not measure "
             "compiler fortification directly. [Alpine census](eco/alpine.md) · "
             "[Alpine compiler probe](toolchain-matrix.md)\n\n")
    text += distro_audit(references)
    text += canary_sensitivity(results)
    return text


def main():
    parser = argparse.ArgumentParser(description="Compare hardening across the frozen ecosystem samples.")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--reports-dir", type=Path, default=ROOT / "reports")
    parser.add_argument("--audit", action="store_true", help="Repeat the fresh registry and distro downloads.")
    parser.add_argument("--canary-audit", action="store_true", help="Refresh the canary absence classifications.")
    parser.add_argument("--jsonl", action="store_true", help="Print one comparison row per ecosystem.")
    args = parser.parse_args()
    results, references = collect(args.data_dir, args.reports_dir)
    if args.jsonl:
        for key, eco in ECOSYSTEMS.items():
            print(json.dumps({"ecosystem": key, "build_model": eco.group, "compiler_operator": eco.compiler,
                              "popularity_source": eco.popularity, **results[key]}, sort_keys=True))
        if not (args.audit or args.canary_audit):
            return 0
    path = args.reports_dir / "compare.md"
    canary = canary_audit_section(args.data_dir.resolve(), path, args.canary_audit)
    audit, success = audit_section(args.data_dir.resolve(), path, args.audit)
    aggregate.write_output(path, comparison_report(results, references) + canary + audit)
    if not args.jsonl:
        print(f"Wrote {len(results)} ecosystem comparisons to {path}.")
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
