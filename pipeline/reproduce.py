from collections import Counter, defaultdict
import csv
import math
from pathlib import Path
import re
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import aggregate

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
POLICIES = ("manylinux2014", "manylinux 2.28", "manylinux 2.34")


def package_rows():
    return aggregate.read_jsonl(DATA / "results/packages.jsonl")


def package_tables():
    identity = ("name", "version", "rank", "downloads", "artifact", "headline")
    markers = ("binary_count", "c_cpp_binary_count", "canary_binary_count",
               "canary_any", "canary_all", "fortify_status", "relro_status",
               "bind_now_all", "nx_all", "cet_ibt_all", "cet_shstk_all")
    packages = package_rows()
    for ecosystem in ("pypi", "npm"):
        with (REPORTS / f"packages-{ecosystem}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow((*identity, *markers, *(f"bundled_{key}" for key in markers)))
            for row in packages:
                if row["ecosystem"] == ecosystem:
                    writer.writerow([*(row.get(key) for key in identity),
                                     *(row[key] for key in markers),
                                     *(row["bundled"][key] for key in markers)])


def fraction(numerator, denominator):
    return f"{numerator:,}/{denominator:,} ({100 * numerator / denominator:.2f}%)"


def npm_coverage():
    _, _, artifacts, _, reconciliation, duplicates, _ = aggregate.gather(DATA)
    counts, failures = reconciliation["npm"]
    files = [row for key, rows in artifacts.items() if key[0] == "npm" for row in rows]
    formats = Counter(row["format"] for row in files)
    bundled = sum(row["ecosystem"] == "npm" for row in aggregate.read_jsonl(DATA / "results/bundled_libs.jsonl"))
    print("npm scanned", fraction(counts["scanned"], counts["manifest"]))
    print("npm scanned with binary records", counts["scanned_with_records"])
    print("npm completion markers", len((DATA / "results/done_npm.txt").read_text().splitlines()))
    print("npm formats", dict(sorted(formats.items())), "bundled-library rows", bundled)
    print("npm reconciliation", dict(counts))
    print("npm binary parse errors", sum(bool(row["parse_error"]) for row in files))
    print("npm duplicate paths", sum(n for key, n in duplicates.items() if key[0] == "npm"))
    for failure in failures:
        print(failure["package"], failure["error"])


def cet_crosstab():
    projects = [row for row in package_rows() if row["ecosystem"] == "pypi"]
    both = [row for row in projects if row["binary_count"] > 0 and row["bundled"]["binary_count"] > 0]
    states = Counter((row["cet_shstk_all"], row["bundled"]["cet_shstk_all"]) for row in both)
    if any(type(first) is not bool or type(bundled) is not bool for first, bundled in states):
        raise ValueError("Expected boolean CET rollups for positive-count groups")
    print("First-party all marked | Bundled false | Bundled true | Total")
    for first in (False, True):
        low, high = states[first, False], states[first, True]
        print(f"{str(first).lower()} | {low} | {high} | {low + high}")
    print(f"Total | {states[False, False] + states[True, False]} | "
          f"{states[False, True] + states[True, True]} | {len(both)}")
    print("Bundled-only excluded", sum(not row["binary_count"] and row["bundled"]["binary_count"] > 0
                                        for row in projects))


def comparison():
    import compare

    rows, references = compare.collect(DATA, REPORTS)
    print("Ecosystem | Strict canary | Any C/C++ missing | Any eligible ELF misses full RELRO | Sensitivity chart canary | Missing C/C++ ELF | Missing candidate ELF")
    for key, row in rows.items():
        canary = row["canary_comparison"]
        pairs = (canary["all_cpp"][0], canary["any_cpp"][0], row["rates"]["Full RELRO missing"][0],
                 row["rates"]["Canary missing"][0], canary["binary_cpp"], canary["binary_candidate"])
        print(f"{key} | " + " | ".join(fraction(*pair) for pair in pairs))

    fedora = references["fedora"]
    print(f"Fedora GHC-bearing projects with a loose miss: {fedora['ghc_gaps']}/{fedora['all_gaps']}. "
          f"GHC-bearing projects sharing an identical ELF: {fedora['ghc_duplicate_packages']}/{fedora['ghc']}")

    frozen = [row for row in package_rows() if row["ecosystem"] == "pypi" and row["c_cpp_binary_count"] > 0]
    scopes = {
        "frozen PyPI": frozen,
        "frozen PyPI, one file": [row for row in frozen if row["c_cpp_binary_count"] == 1],
        "frozen PyPI, multiple files": [row for row in frozen if row["c_cpp_binary_count"] > 1],
        "frozen PyPI, final releases": [row for row in frozen if not row["prerelease"]],
    }
    for name, projects in scopes.items():
        strict = sum(not row["canary_any"] for row in projects)
        any_missing = sum(not row["canary_all"] for row in projects)
        print(f"{name} | {fraction(strict, len(projects))} strict | {fraction(any_missing, len(projects))} any")

    _, _, _, views, *_ = aggregate.gather(DATA)
    first_party = {
        name: [row for row in populations["headline"] if row["owner"] == "first_party"]
        for (ecosystem, name), populations in sorted(views.items()) if ecosystem == "pypi"
    }
    print("Revised PyPI language crosswalk, files passing the frozen C/C++ screen but excluded by the revised one")
    for name, binaries in first_party.items():
        for row in binaries:
            if row["is_c_cpp"] and not compare.identified_cpp(row):
                print(name, row["sha256"], row["path"], compare.alternate_language(row))

    unique = {row["sha256"]: row["canary"] for files in first_party.values()
              for row in files if compare.identified_cpp(row)}
    print("Revised PyPI first-party C/C++ missing canary by unique ELF digest",
          fraction(sum(not marked for marked in unique.values()), len(unique)))


def compiler_coverage():
    from charts import COVERAGE

    _, _, _, views, *_ = aggregate.gather(DATA)
    groups = defaultdict(list)
    for (ecosystem, _), populations in views.items():
        for row in populations["headline"]:
            if row["owner"] == "first_party" and row["is_c_cpp"]:
                groups[ecosystem, aggregate.compiler_group(row)].append(row)
    print("Ecosystem | Compiler group | " + " | ".join(item[0] for item in COVERAGE))
    for (ecosystem, group), files in sorted(groups.items(), key=lambda item: (item[0][0], -len(item[1]), item[0][1])):
        cells = []
        for index, (_, _, _, observed) in enumerate(COVERAGE):
            eligible = [row for row in files if index != 1 or row["fortify_status"] in aggregate.FORTIFY[:-1]]
            cells.append(fraction(sum(observed(row) for row in eligible), len(eligible)) if eligible else "0/0")
        print(f"{ecosystem} | {group} | " + " | ".join(cells))


def report_table(text, header, column_count):
    for line in text.split(header, 1)[1].splitlines()[2:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != column_count:
            raise ValueError(f"Wrong column count in {line}")
        yield cells


def canary_audit():
    report = (REPORTS / "compare.md").read_text()
    section = report.split("<summary>PyPI · every audited missing-canary ELF</summary>", 1)[1]
    rows = list(report_table(section, "| Package | Pinned artifact | ELF path | Class | Evidence | Fresh byte check |", 6))
    print(f"{len(rows)} files in {len({row[0] for row in rows})} projects")
    for code in ("a", "b", "c", "c?", "u"):
        print(code, sum(row[3] == code for row in rows))
    print("Fresh byte checks", sum(row[5] == "yes" for row in rows))


def attribution():
    labels = aggregate.read_jsonl(DATA / "results/attribution.jsonl")
    by_ecosystem = defaultdict(list)
    for name, change in (("pypi_top", "A"), ("pypi_tail", "A"), ("npm", "B")):
        cohort = [row for row in labels if row["cohort"] == name]
        candidates = [row for row in cohort if aggregate.tool_change(row) == change]
        by_ecosystem["npm" if name == "npm" else "pypi"].extend(candidates)
        bundled = [row for row in candidates if row["bundled"]["binary_count"] > 0]
        missing = sum(not row["bundled"]["relro_full_all"] for row in bundled)
        print(f"{name} candidates {len(candidates)}/{len(cohort)}, "
              f"uses_cibuildwheel=true {sum(row['uses_cibuildwheel'] is True for row in candidates)}, "
              f"bundled eligible {len(bundled)}, bundled full RELRO misses {missing}")
    for ecosystem, candidates in by_ecosystem.items():
        remaining = sum(row["bundled"]["binary_count"] == 0 or row["bundled"]["relro_full_all"]
                        for row in candidates)
        print(f"{ecosystem} first-party-only RELRO upper bound {remaining}/{len(candidates)}")
    print("Toolchain default labels", Counter(row["ecosystem"] for row in labels if row["root_cause"] == "toolchain_default"))

    report = (REPORTS / "attribution_validation.md").read_text()
    records = report.split("## Package records", 1)[1].split("## Verification", 1)[0]
    judgments = re.findall(r"\*\*Independent\*\* (.*?)\. \*\*Shard\*\* (.*?)\.", records)
    agreed = [[left == right for left, right in zip(re.findall(r"`([^`]+)`", independent),
                                                    re.findall(r"`([^`]+)`", shard), strict=True)]
              for independent, shard in judgments]
    if len(agreed) != 30 or any(len(row) != 3 for row in agreed):
        raise ValueError("Expected 30 judgments, each with three fields")
    print(f"Blinded agreement: cause {sum(row[0] for row in agreed)}/30, tool {sum(row[1] for row in agreed)}/30, "
          f"fixability {sum(row[2] for row in agreed)}/30, all fields {sum(all(row) for row in agreed)}/30")
    print("Confirmed release path, opted in, changed artifact, shipped: unknown for each cohort")


def geometric_change(ratios):
    return math.expm1(sum(math.log(ratio) for ratio in ratios) / len(ratios)) * 100


def instruction_trials(rows, columns):
    ratios = []
    for row in rows:
        baseline, hardened = (tuple(int(sample.strip()) for sample in row[index].split(",")) for index in columns)
        if len(baseline) != 3 or len(hardened) != 3:
            raise ValueError(f"Expected three samples per mode for {row[0]}")
        ratios.append(median(hardened) / median(baseline))
    if len(ratios) != 20:
        raise ValueError("Expected 20 workloads")
    return ratios


def benchmark():
    prototype = list(report_table((REPORTS / "fix-REPORT.md").read_text(),
                                  "| Package | Version | Published | Baseline | Hardened | Tests B / H | Instructions | Wall overhead and median [IQR] B / H | Policies and max glibc |",
                                  9))
    ratios = {row[0]: 1 + float(row[6].partition("%")[0]) / 100 for row in prototype}
    print(f"Prototype with Node CET, recomputed from rounded per-workload deltas: {geometric_change(list(ratios.values())):+.4f}%")
    for name in ("regex", "ujson"):
        print(f"{name} {(ratios[name] - 1) * 100:+.2f}%")

    verifier = (REPORTS / "fix-VERIFY.md").read_text()
    archived = report_table(verifier, "| Package | CPU / wall iterations / Callgrind iterations | Baseline I refs | Hardened I refs | Change |", 5)
    fresh = report_table(verifier, "| Package | Baseline native Callgrind totals | Hardened native Callgrind totals | Fresh change |", 4)
    for name, rows, columns in (("Archived", archived, (2, 3)), ("Fresh", fresh, (1, 2))):
        print(f"{name} verifier without Node CET: {geometric_change(instruction_trials(rows, columns)):+.6f}%")

    tests = {"Python": Counter(), "Node": Counter()}
    repairs = []
    for row in prototype:
        policy = row[8]
        language = "Python" if "✓" in policy else "Node"
        baseline = re.match(r"(\d+)/(\d+)(?: \((\d+) skip/xfail\))?", row[5])
        passed, failed, skipped = (int(value or 0) for value in baseline.groups())
        tests[language].update(passed=passed, failed=failed, skipped=skipped)
        if language == "Python":
            repairs.append(policy.partition(" · ")[0].split(" / "))
    print("Suite cases per mode", {name: dict(counts) for name, counts in tests.items()})
    for index, name in enumerate(POLICIES):
        print(name, f"{sum(row[index] == '✓' for row in repairs)}/{len(repairs)}")


COMMANDS = {
    "packages": package_tables,
    "npm": npm_coverage,
    "comparison": comparison,
    "compiler": compiler_coverage,
    "cet": cet_crosstab,
    "canary-audit": canary_audit,
    "attribution": attribution,
    "benchmark": benchmark,
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit("Choose one command: " + ", ".join(COMMANDS))
    COMMANDS[sys.argv[1]]()
