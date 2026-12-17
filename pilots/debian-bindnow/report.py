import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "logs"
ARMS = ("stock", "now")


def load(path, default):
    return json.loads(path.read_text()) if path.is_file() else default


def tests(path):
    if not path.is_file():
        return {}
    result = {}
    for line in path.read_text().splitlines():
        fields = line.split(maxsplit=2)
        if len(fields) >= 2 and fields[1] in {"PASS", "FAIL", "SKIP", "FLAKY", "ERROR"}:
            result[fields[0]] = {"status": fields[1], "detail": fields[2] if len(fields) > 2 else ""}
    return result


def classify(elf):
    if not elf["gnu_relro"]:
        return "no_relro"
    return "full" if elf["now"] else "partial"


def evidence(profile, screened):
    directory = LOGS / profile["source"]
    status = load(directory / "status.json", {})
    attempts = [load(path, {}) for path in sorted(directory.glob("attempt-*-status.json"))]
    selected = status
    if attempts and not status.get("finished"):
        selected = max([*attempts, status], key=lambda attempt: (
            sum(arm.get("build", {}).get("rc") == 0 for arm in attempt.get("arms", {}).values()),
            sum(bool(arm.get("checks")) for arm in attempt.get("arms", {}).values()),
            attempt.get("started", ""),
        ))
    row = {**profile, "index": screened, "status": selected, "attempts": attempts, "arms": {}}
    members = {}
    for arm in ARMS:
        inventory = load(directory / f"{arm}-elf.json", [])
        members[arm] = {
            (binary["package"], elf["path"]): elf for binary in inventory if binary["kind"] != "debug"
            for elf in binary["elf"] if elf["dynamic"] and elf["type"] in {"DYN", "EXEC"} and elf["readelf_rc"] == 0
        }
        row["arms"][arm] = {
            "elf_inventory": inventory,
            "elf_total": sum(len(binary["elf"]) for binary in inventory),
            "readelf_failures": sum(elf["readelf_rc"] != 0 for binary in inventory for elf in binary["elf"]),
            "eligible": dict(Counter(classify(elf) for elf in members[arm].values())),
            "autopkgtests": tests(directory / f"{arm}-autopkgtest-summary"),
        }
    if profile["source"] == "gst-plugins-good1.0":
        supplemental = LOGS / "supplemental-gst-runtime" / "gst-plugins-good1.0"
        if (supplemental / "status.json").is_file():
            row["supplemental_runtime"] = {
                "status": load(supplemental / "status.json", {}),
                "elf_inventory": {arm: load(supplemental / f"{arm}-elf.json", []) for arm in ARMS},
            }
    before, after = (set(members[arm]) for arm in ARMS)
    row["matched"] = dict(Counter(
        f"{classify(members['stock'][key])}_to_{classify(members['now'][key])}" for key in before & after
    ))
    row["only_stock"] = sorted(before - after)
    row["only_now"] = sorted(after - before)
    row["timing"] = load(directory / "timing.json", [])
    return row


def stage(row, arm, key):
    return row["status"].get("arms", {}).get(arm, {}).get(key, {})


def build(row, arm):
    rc = stage(row, arm, "build").get("rc")
    if rc == 0:
        return "pass"
    if rc == 124:
        return "limit"
    if rc is not None:
        return f"fail {rc}"
    if row["status"].get("prepare", {}).get("rc") not in (0, None):
        return "setup failed"
    return "pending"


def check(row, arm, name):
    status = stage(row, arm, "checks").get(name)
    if status == "0":
        return "pass"
    if name == "autopkgtest":
        if status == "no-declared-tests":
            return "none"
        if status == "8":
            return "skip"
        if status == "2":
            return "pass, skips"
    return f"exit {status}" if status else "pending"


def suite(row, arm):
    cases = Counter(case["status"].lower() for case in row["arms"][arm]["autopkgtests"].values())
    return ", ".join(f"{count} {name}" for name, count in sorted(cases.items())) or check(row, arm, "autopkgtest")


def integrity(row, arm):
    before = check(row, arm, "verified_before")
    return check(row, arm, "verified_after") if before == "pass" else before


def status_counts(rows):
    totals = {"target_sources": len(rows), "build_pairs": 0, "autopkgtest_pass_pairs": 0, "autopkgtest_superficial_only_pairs": 0, "probe_pass_pairs": 0,
              "install_verified_pairs": 0, "autopkgtest_case_totals": {}, "build_pass": {}, "elf_total": {},
              "eligible": {}, "matched": {}, "differentials": [], "timed_library_pairs": 0}
    matched = Counter()
    for row in rows:
        matched.update(row["matched"])
        totals["timed_library_pairs"] += sum(bool(item["pairs"]) and "error" not in item for item in row["timing"])
        totals["build_pairs"] += all(build(row, arm) == "pass" for arm in ARMS)
        totals["probe_pass_pairs"] += all(check(row, arm, "probe") == "pass" for arm in ARMS)
        if all(integrity(row, arm) == "pass" for arm in ARMS):
            totals["install_verified_pairs"] += 1
            passing_pairs = [
                [case for case in row["arms"][arm]["autopkgtests"].values() if case["status"] == "PASS"]
                for arm in ARMS
            ]
            if all(passing_pairs) and all(check(row, arm, "autopkgtest") in {"pass", "pass, skips", "skip"} for arm in ARMS):
                totals["autopkgtest_pass_pairs"] += 1
                totals["autopkgtest_superficial_only_pairs"] += all(
                    "superficial" in case["detail"] for cases in passing_pairs for case in cases
                )
        comparisons = {
            name: [stage(row, arm, "checks").get(name) for arm in ARMS]
            for name in ("probe", "verified_before", "verified_after", "autopkgtest")
        }
        comparisons["build"] = [str(stage(row, arm, "build").get("rc", "")) or None for arm in ARMS]
        for name, (stock, now) in comparisons.items():
            passing = {"0", "2"} if name == "autopkgtest" else {"0"}
            if stock in passing and now not in passing | {None}:
                totals["differentials"].append({"source": row["source"], "check": name, "stock": stock, "now": now})
        stock_cases = row["arms"]["stock"]["autopkgtests"]
        now_cases = row["arms"]["now"]["autopkgtests"]
        for name in sorted(stock_cases.keys() & now_cases.keys()):
            if stock_cases[name]["status"] == "PASS" and now_cases[name]["status"] != "PASS":
                totals["differentials"].append({"source": row["source"], "check": name, "stock": stock_cases[name],
                                                 "now": now_cases[name]})
    for arm in ARMS:
        totals["build_pass"][arm] = sum(build(row, arm) == "pass" for row in rows)
        totals["elf_total"][arm] = sum(row["arms"][arm]["elf_total"] for row in rows)
        classes = Counter()
        cases = Counter()
        for row in rows:
            classes.update(row["arms"][arm]["eligible"])
            cases.update(case["status"] for case in row["arms"][arm]["autopkgtests"].values())
        totals["eligible"][arm] = dict(classes)
        totals["autopkgtest_case_totals"][arm] = dict(cases)
    totals["matched"] = dict(matched)
    totals["paired_elf_eligible"] = {
        arm: dict(sum((Counter(row["arms"][arm]["eligible"]) for row in rows
                       if all(build(row, other) == "pass" for other in ARMS)), Counter()))
        for arm in ARMS
    }
    return totals


def render(rows, totals):
    stock = totals["eligible"]["stock"]
    now = totals["eligible"]["now"]
    lines = [
        "# Debian sid amd64 default bindnow trial",
        "",
        f"**{totals['build_pairs']} of {len(rows)} selected source packages have successful paired builds.**",
        "",
        "| Trial total | Result |",
        "| --- | ---: |",
        f"| Successful stock / bindnow builds | {totals['build_pass']['stock']} / {totals['build_pass']['now']} |",
        f"| All ELF members scanned, stock / bindnow | {totals['elf_total']['stock']} / {totals['elf_total']['now']} |",
        f"| Eligible ELF members with full RELRO across scanned arms, stock / bindnow | {stock.get('full', 0)} / {now.get('full', 0)} |",
        f"| Eligible ELF members with partial RELRO, stock / bindnow | {stock.get('partial', 0)} / {now.get('partial', 0)} |",
        f"| Eligible ELF members without GNU_RELRO, stock / bindnow | {stock.get('no_relro', 0)} / {now.get('no_relro', 0)} |",
        f"| Matched eligible paths moving from partial to full RELRO | {totals['matched'].get('partial_to_full', 0)} |",
        f"| Matched eligible paths remaining partial | {totals['matched'].get('partial_to_partial', 0)} |",
        f"| Pairs with rebuilt versions and ELF hashes verified before and after tests | {totals['install_verified_pairs']} |",
        f"| Pairs with verified installs and passing autopkgtests on both sides | {totals['autopkgtest_pass_pairs']} |",
        f"| Of those, pairs with superficial passes only | {totals['autopkgtest_superficial_only_pairs']} |",
        f"| Pairs passing the additional runtime probe on both sides | {totals['probe_pass_pairs']} |",
        f"| Autopkgtest cases passed, stock / bindnow | {totals['autopkgtest_case_totals']['stock'].get('PASS', 0)} / {totals['autopkgtest_case_totals']['now'].get('PASS', 0)} |",
        f"| Autopkgtest cases skipped, stock / bindnow | {totals['autopkgtest_case_totals']['stock'].get('SKIP', 0)} / {totals['autopkgtest_case_totals']['now'].get('SKIP', 0)} |",
        f"| Autopkgtest cases failed, stock / bindnow | {totals['autopkgtest_case_totals']['stock'].get('FAIL', 0)} / {totals['autopkgtest_case_totals']['now'].get('FAIL', 0)} |",
        f"| Libraries with completed paired timings | {totals['timed_library_pairs']} |",
        "",
        "Matching ELF members share the binary package name and installed path. The eligible counts cover dynamically linked executables and shared objects. The complete inventory includes static and debug ELF members, installer packages, and parse errors. [Machine-readable results](results.json) · [Method](METHOD.md)",
        "",
        "## Per-package results",
        "",
        "Paired columns list stock / bindnow. Installed integrity covers ELF hashes and local versions before and after testing. None indicates a source declares no autopkgtests. Pending indicates the stage has no recorded verdict.",
        "",
        "| Source | Sid version | Builds | Full/eligible stock | Full/eligible bindnow | Partial to full | Autopkgtests | Runtime probe | Installed integrity |",
        "| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |",
    ]
    for row in rows:
        name = row["source"]
        status = row["status"]
        display = f"[{name}](logs/{name}/)" if status else name
        version = status.get("version") or row["index"]["versions_in_index"].split()[-1]
        builds = " / ".join(build(row, arm) for arm in ARMS)
        counts = []
        for arm in ARMS:
            classes = row["arms"][arm]["eligible"]
            counts.append(f"{classes.get('full', 0)}/{sum(classes.values())}" if row["arms"][arm]["elf_inventory"] else "-")
        moves = row["matched"].get("partial_to_full", 0) if all(build(row, arm) == "pass" for arm in ARMS) else "-"
        suites = " / ".join(suite(row, arm) for arm in ARMS)
        probes = " / ".join(check(row, arm, "probe") for arm in ARMS)
        installs = " / ".join(integrity(row, arm) for arm in ARMS)
        lines.append(f"| {display} | {version} | {builds} | {counts[0]} | {counts[1]} | {moves} | {suites} | {probes} | {installs} |")
    timings = [(row["source"], item) for row in rows for item in row["timing"] if item["pairs"] and "error" not in item]
    if timings:
        lines.extend((
            "", "## Warm-cache timing", "",
            "All times are in milliseconds. Each delta is the median of the bindnow minus stock differences within pairs.",
            "",
            "| Source | DSO | Pairs | Dlopen stock / bindnow | Dlopen delta | Startup stock / bindnow | Startup delta |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ))
        for source, item in timings:
            medians = {metric: " / ".join(f"{median(pair[arm][metric] for pair in item['pairs']) / 1e6:.3f}" for arm in ARMS)
                       for metric in ("dlopen_ns", "process_ns")}
            delta = {metric: f"{value / 1e6:+.3f}" for metric, value in item["median_paired_delta_ns"].items()}
            dso = Path(item["path"]).name
            lines.append(f"| {source} | [{dso}](logs/{source}/timing.json) | {len(item['pairs'])} | "
                         f"{medians['dlopen_ns']} | {delta['dlopen_ns']} | {medians['process_ns']} | {delta['process_ns']} |")
    for row in rows:
        supplemental = row.get("supplemental_runtime")
        if supplemental:
            result = supplemental["status"]
            probes = " / ".join(check({"status": result}, arm, "probe") for arm in ARMS)
            installs = " / ".join(integrity({"status": result}, arm) for arm in ARMS)
            lines.extend(("", "## GStreamer good installed probe", "",
                          f"The supplemental packages used the same default comparison with build-time testing disabled in both arms. "
                          f"The installed probes returned {probes} and package integrity returned {installs}. "
                          "The primary build table retains the ordinary build suite verdicts. "
                          "[Supplemental evidence](logs/supplemental-gst-runtime/gst-plugins-good1.0/)", ""))
    if totals["differentials"] or (ROOT / "DIFFERENTIALS.md").is_file():
        lines.extend(("", "## Differential observations", "", "[Diagnosis and reruns](DIFFERENTIALS.md)", ""))
        for item in totals["differentials"]:
            lines.append(f"- {item['source']} produced a different outcome for {item['check']}. [Raw evidence](logs/{item['source']}/)")
    return "\n".join(lines) + "\n"


def main():
    with (ROOT / "cohort.tsv").open() as file:
        cohort = list(csv.DictReader(file, delimiter="\t"))
    with (LOGS / "cohort-index.tsv").open() as file:
        index = {row["source"]: row for row in csv.DictReader(file, delimiter="\t")}
    rows = [evidence(profile, index[profile["source"]]) for profile in cohort]
    totals = status_counts(rows)
    (ROOT / "results.json").write_text(json.dumps({"totals": totals, "sources": rows}, indent=2) + "\n")
    (ROOT / "RESULTS.md").write_text(render(rows, totals))
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
