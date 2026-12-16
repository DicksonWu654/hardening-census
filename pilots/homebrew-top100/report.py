import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
TMP = ROOT / "tmp"
RESULTS = ROOT / "results.json"
SIDES = ("stock", "patched")
STAGES = ("build", "test", "linkage")
RELRO = ("partial", "full", "none")
STATUSES = {"ok": "OK", "fail": "FAIL", "interrupted": "STOP", "not_run": "—"}
TERMINAL = {"ok", "fail"}
VERDICTS = {
    "pass": "All six pass",
    "also_fails_on_stock": "Fails on both pins",
    "stock_failure": "Stock-side failure",
    "unrelated_patched_failure": "Unrelated patched failure",
    "regression": "Flag regression",
    "unresolved": "Attribution pending",
    "infrastructure": "Infrastructure blocked",
    "incomplete": "Incomplete",
}
INFRASTRUCTURE = re.compile(r"Failed to download|curl: \(\d+\)|No space left|Could not resolve|Temporary failure in name resolution|Error response from daemon", re.I)
IMPORTANT = re.compile(r"symbol lookup error|undefined symbol|undefined reference|^Error:|^error:| \(Failed\)$|CMake Error|Failed to download|not found|failed to|assertion|EnvironmentError", re.I)
HOST_SAMPLE = re.compile(r"/ (\d+(?:\.\d+)?) GiB, /work (\d+(?:\.\d+)?) GiB, CPU package (\d+(?:\.\d+)?) C")
DISK_EVENT = re.compile(r"Disk guard: / (\d+(?:\.\d+)?) GiB, /work (\d+(?:\.\d+)?) GiB")


def code(value):
    ticks = chr(96)
    delimiter = ticks * (1 + max((len(m.group()) for m in re.finditer(ticks + "+", value)), default=0))
    spacer = " " if value.startswith(ticks) or value.endswith(ticks) else ""
    return delimiter + spacer + value + spacer + delimiter


def status(lane, stage):
    info = (lane or {}).get("stages", {}).get(stage)
    if info is None:
        return "not_run"
    exit_code = info.get("exit_code")
    if exit_code is None:
        return "interrupted"
    return "ok" if exit_code == 0 else "fail"


def lane_of(attempt, side):
    return (attempt or {}).get(side) or {}


def primary_attempt(row):
    return next((a for a in row["attempts"] if a["attempt"] == row["primary_attempt"] and a["host"] == row["host"]), {})


def errors(lane, stage):
    lines = lane.get("stages", {}).get(stage, {}).get("error_lines", [])
    if isinstance(lines, str):
        lines = lines.splitlines()
    relevant = [line for line in lines if IMPORTANT.search(line)]
    return list(dict.fromkeys(relevant or lines[-6:]))[-8:]


def classify(stage, attempt):
    stock = lane_of(attempt, "stock")
    patched = lane_of(attempt, "patched")
    before = errors(stock, stage)
    after = errors(patched, stage)
    stock_status = status(stock, stage)
    shared_errors = set(before) & set(after)
    if stock_status == "fail" and any(INFRASTRUCTURE.search(line) for line in shared_errors):
        classification = "also_fails_on_stock_infrastructure"
        explanation = "Both lanes returned the same download or host error."
    elif stock_status == "fail" and shared_errors:
        classification = "also_fails_on_stock"
        explanation = "The stock and patched logs show a matching failure signature."
    elif stock_status == "fail":
        classification = "both_fail_cause_unresolved"
        explanation = "Both lanes failed. The available errors require comparison."
    elif stock_status == "ok":
        classification = "patched_only_cause_unresolved"
        explanation = "The stock command passed in this pair. The difference requires a rerun or loader evidence for attribution."
    else:
        classification = "stock_comparison_unavailable"
        explanation = "The corresponding stock command did not finish."
    return dict(classification=classification, explanation=explanation, stock_error="\n".join(before), patched_error="\n".join(after))


def source_receipt(lane, pins):
    receipt = lane.get("target_receipt") or {}
    source = receipt.get("source") or {}
    return (
        receipt.get("poured_from_bottle") is False
        and receipt.get("loaded_from_api") is False
        and source.get("tap") == "homebrew/core"
        and lane.get("core_git_head") == pins["homebrew_core"]
        and source.get("tap_git_head") in (None, pins["homebrew_core"])
    )


def infrastructure_build(attempt):
    return attempt["attempt"] == "r1-disk-retry" or any(
        INFRASTRUCTURE.search(line)
        for side in SIDES for line in errors(lane_of(attempt, side), "build")
    )


def score(attempt, pins):
    lanes = [lane_of(attempt, side) for side in SIDES]
    pairs = sum(all(status(lane, stage) in TERMINAL for lane in lanes) for stage in STAGES)
    passed = sum(status(lane, stage) == "ok" for lane in lanes for stage in STAGES)
    observed = sum(status(lane, stage) in TERMINAL for lane in lanes for stage in STAGES)
    attempted = sum(status(lane, stage) != "not_run" for lane in lanes for stage in STAGES)
    usable = sum(status(lane, "build") == "ok" and lane.get("relro") is not None for lane in lanes)
    receipts = sum(source_receipt(lane, pins) for lane in lanes)
    builds = sum(status(lane, "build") in TERMINAL for lane in lanes)
    return (builds == 2 and not infrastructure_build(attempt), usable, pairs, passed, observed, receipts, attempted,
            builds, attempt["host"] == "colo1")


def verdict(row, selected):
    comparisons = row["all_attempt_failure_comparisons"]
    if any(failure["classification"] == "caused_by_change" for failure in comparisons):
        return "regression"
    if selected is None or any(
        lane["build"] not in TERMINAL or (
            lane["build"] == "ok" and any(lane[stage] not in TERMINAL for stage in ("test", "linkage"))
        )
        for lane in row["status"].values()
    ):
        return "incomplete"
    if infrastructure_build(selected):
        return "infrastructure"
    primary = {failure["classification"] for failure in row["failure_comparison"].values()}
    if any("unresolved" in value or value == "stock_comparison_unavailable" for value in primary):
        return "unresolved"
    if primary & {"also_fails_on_stock", "also_fails_on_stock_infrastructure"}:
        return "also_fails_on_stock"
    if primary:
        return "unrelated_patched_failure"
    if any(value == "fail" for value in row["status"]["stock"].values()):
        return "stock_failure"
    return "pass"


def merge(data):
    path = ROOT / "failure-reviews.json"
    reviews = json.loads(path.read_text()) if path.exists() else {}
    new = defaultdict(list)
    for file in sorted((TMP / "attempts").glob("*.json")):
        new[int(file.name.split("-")[0])].append(json.loads(file.read_text()))
    pins = data["metadata"]["pins"]
    for row in data["formulae"]:
        historical = {(r["host"], r["attempt"], r["stage"]): r for r in row["all_attempt_failure_comparisons"]}
        by_identity = {(a["host"], a["attempt"]): a for a in row["attempts"]}
        by_identity.update(((a["host"], a["attempt"]), a) for a in new[row["sample_rank"]])
        attempts = list(by_identity.values())
        row["attempts"] = attempts
        by_attempt = {}
        for attempt in attempts:
            comparisons = {}
            for stage in STAGES:
                if status(attempt.get("patched"), stage) != "fail":
                    continue
                tag, host = attempt["attempt"], attempt["host"]
                comparison = historical.get((host, tag, stage)) or classify(stage, attempt)
                comparison.update(reviews.get(f"{row['formula']}/{tag}/{stage}", {}))
                comparison.update(attempt=tag, host=host, stage=stage)
                comparisons[stage] = comparison
            by_attempt[attempt["host"], attempt["attempt"]] = comparisons
        selected = max(attempts, key=lambda a: score(a, pins), default=None)
        row["primary_attempt"] = selected["attempt"] if selected else None
        row["host"] = selected["host"] if selected and any(
            status(selected.get(side), "build") != "not_run" for side in SIDES
        ) else None
        row["status"] = {
            side: {stage: status(lane_of(selected, side), stage) for stage in STAGES}
            for side in SIDES
        }
        row["relro"] = {side: lane_of(selected, side).get("relro") for side in SIDES}
        row["paired_relro_valid"] = all(
            row["status"][side]["build"] == "ok" and row["relro"][side] is not None for side in SIDES
        )
        inventories = {side: lane_of(selected, side).get("shared_objects", {}) for side in SIDES}
        paths = sorted(set(inventories["stock"]) | set(inventories["patched"]))
        row["shared_objects_before_after"] = {
            path: {side: inventories[side].get(path) for side in SIDES} for path in paths
        }
        row["source_receipts_verified"] = {side: source_receipt(lane_of(selected, side), pins) for side in SIDES}
        row["matching_dependency_receipts_on_success"] = None
        if row["paired_relro_valid"] and all(row["source_receipts_verified"].values()):
            deps = [lane_of(selected, side)["dependency_receipts"] for side in SIDES]
            row["matching_dependency_receipts_on_success"] = deps[0] == deps[1]
        row["failure_comparison"] = by_attempt.get((selected["host"], selected["attempt"]), {}) if selected else {}
        row["all_attempt_failure_comparisons"] = [r for a in by_attempt.values() for r in a.values()]
        row["verdict"] = verdict(row, selected)
    return data


def totals(rows):
    stages = {side: {stage: Counter() for stage in STAGES} for side in SIDES}
    relro = {side: Counter({kind: 0 for kind in RELRO}) for side in SIDES}
    transitions = Counter()
    by_host = defaultdict(Counter)
    primary_failures = Counter()
    observed_failures = Counter()
    reasons = Counter()
    for row in rows:
        summary = by_host[row["host"] or "unassigned"]
        summary["formulae"] += 1
        summary["paired_verdicts"] += row["verdict"] not in {"incomplete", "infrastructure", "unresolved"}
        for side in SIDES:
            for stage in STAGES:
                stages[side][stage][row["status"][side][stage]] += 1
        builds = [row["status"][side]["build"] for side in SIDES]
        commands = [row["status"][side][stage] for side in SIDES for stage in STAGES]
        if all(s in TERMINAL for s in builds):
            chosen = primary_attempt(row)
            summary["terminal_build_pairs"] += 1
            summary["non_infrastructure_build_pairs"] += not infrastructure_build(chosen)
        summary["successful_build_pairs"] += builds == ["ok", "ok"]
        summary["all_six_commands_terminal"] += all(s in TERMINAL for s in commands)
        summary["all_six_commands_pass"] += commands == ["ok"] * 6
        summary["paired_relro_inventories"] += row["paired_relro_valid"]
        if row["paired_relro_valid"]:
            for side in SIDES:
                relro[side].update(row["relro"][side])
            changed = Counter(
                f"{d['stock'] or 'absent'} -> {d['patched'] or 'absent'}"
                for d in row["shared_objects_before_after"].values()
            )
            transitions.update(changed)
            summary["formulae_with_partial_to_full"] += bool(changed["partial -> full"])
        primary_failures.update(r["classification"] for r in row["failure_comparison"].values())
        observed_failures.update(r["classification"] for r in row["all_attempt_failure_comparisons"])
        for attempt in row["attempts"]:
            for side in (*SIDES, "fetch"):
                reason = lane_of(attempt, side).get("stop_reason")
                if reason:
                    reasons[reason] += 1
    combined = Counter()
    for counts in by_host.values():
        combined.update(counts)
    return dict(
        sample_size=len(rows), **combined, by_host=by_host, stage_counts=stages,
        verdict_counts=Counter(row["verdict"] for row in rows),
        paired_dso_relro=relro, path_transitions=transitions, failure_classes=primary_failures,
        all_attempt_failure_classes=observed_failures,
        confirmed_regression_formulae=sorted({row["formula"] for row in rows for failure in row["all_attempt_failure_comparisons"]
                                              if failure["classification"] == "caused_by_change"}),
        stop_reasons_across_attempts=reasons,
    )


def host_samples():
    live = sorted(TMP.glob("runner*.log"))
    logs = [log.read_text() for log in live]
    for compressed in sorted((ROOT / "logs/colo1").glob("runner*.log.gz")):
        if any(f"{path.name}.gz" == compressed.name for path in live):
            continue
        with gzip.open(compressed, "rt") as log:
            logs.append(log.read())
    samples = [tuple(map(float, m.groups())) for log in logs for m in HOST_SAMPLE.finditer(log)]
    guard_events = [tuple(map(float, m.groups())) for log in logs for m in DISK_EVENT.finditer(log)]
    if not samples:
        return {}
    return dict(
        minimum_sampled_root_gib=min(v[0] for v in samples + guard_events),
        minimum_sampled_work_gib=min(v[1] for v in samples + guard_events),
        maximum_logged_package_temperature_c=max(v[2] for v in samples),
        logged_samples=len(samples),
        disk_guard_observations=len(guard_events),
        below_root_floor=sum(v[0] < 30 for v in samples + guard_events),
    )


def links(attempt, sides=SIDES):
    return [f"[{side}]({lane_of(attempt, side)['log']})" for side in sides if lane_of(attempt, side).get("log")]


def build_jobs(rows, host):
    return sorted({
        lane["make_jobs"]
        for row in rows if row["host"] == host
        for side in SIDES if (lane := lane_of(primary_attempt(row), side)).get("make_jobs")
        and status(lane, "build") in TERMINAL
    })


def build_report(data, final, end_reason):
    metadata, counts = data["metadata"], data["totals"]
    rows = data["formulae"]
    reviewed = [(row, r) for row in rows for r in row["all_attempt_failure_comparisons"]]
    regressions = {row["formula"] for row, r in reviewed if r["classification"] == "caused_by_change"}
    unresolved = sum(
        "unresolved" in r["classification"] or r["classification"] == "stock_comparison_unavailable"
        for _, r in reviewed
    )
    pins = metadata["pins"]
    phase = "Final" if final else "In progress"
    preparation_logs = [
        ("pins.log.gz", "colo1 original revision checks"),
        ("preparation.log.gz", "colo1 continuation revision checks"),
        ("image-home.log.gz", "colo1 continuation image check"),
        ("preparation-r3.log.gz", "colo1 final-round revision checks"),
        ("image-home-r3.log.gz", "colo1 final-round image check"),
    ]
    pin_links = ["[Flag change](https://github.com/DicksonWu654/brew/commit/218654aac4988ff71a188f65fa060cd8844b52e6)"]
    pin_links.extend(f"[{label}](logs/colo1/{path})" for path, label in preparation_logs if (ROOT / "logs/colo1" / path).is_file())
    reused_stock = []
    for row in rows:
        selected = primary_attempt(row)
        lane = lane_of(selected, "stock")
        if lane.get("reused_from_attempt") and lane_of(selected, "patched"):
            reused_stock.append(f"{code(row['formula'])} ({code(lane['reused_from_attempt'])})")
    parts = [
        "# Homebrew Linux shared-library immediate binding",
        "",
        f"**{phase} · {metadata['generated']}**",
        "",
        f"**{counts['paired_verdicts']}/{len(rows)}** formulae reached a paired verdict. "
        f"**{counts['successful_build_pairs']}** built successfully on both and **{counts['all_six_commands_pass']}** "
        f"passed both builds, both recipe tests and both linkage checks. "
        f"**{len(regressions)}** formulae had a confirmed regression from the flag change.",
        "",
        "## Selection",
        "",
        "The sample carries forward colo2’s Homebrew core install ranking for the API’s 30-day window "
        "from **2026-11-16 through 2026-12-16**. The public formula counts combine platforms. "
        "The public OS report groups events by OS version, so the original ranking used all-platform counts "
        "as a proxy for Linux popularity. It summed option variants under canonical names, included dependency "
        "installs, upgrades and reinstalls, and sorted by decreasing count with formula name as the tiebreaker. "
        "[Install counts](https://formulae.brew.sh/api/analytics/install/homebrew-core/30d.json) · "
        "[OS totals](https://formulae.brew.sh/api/analytics/os-version/30d.json) · "
        "[Analytics groupings](https://github.com/Homebrew/brew/blob/main/Library/Homebrew/utils/analytics/influx.rb)",
        "",
        "For each ranked formula in pinned core, colo2 streamed its pinned x86_64_linux or all bottle "
        "from GHCR and verified the recipe SHA-256. Eligibility required a regular ELF ET_DYN member "
        "with a dynamic segment and either a SONAME or no interpreter. The selector excluded PIEs, "
        "symlinks and tar hard-link entries. It included loadable plugins, language extensions and bundled "
        "private libraries. The first 100 eligible formulae form the sample. "
        "[Selection evidence and machine-readable results](results.json)",
        "",
        "## Paired environment",
        "",
        f"- Official Linux x86-64 image {code(pins['official_image'])} from OCI index {code(pins['oci_index'])}. "
        "The container uses Ubuntu 24.04.5, glibc 2.39, GCC 13.3.0 and binutils 2.42.",
        f"- Stock Brew {code(pins['brew_stock'])}. Patched Brew {code(pins['brew_patched'])}. "
        f"Pinned homebrew-core {code(pins['homebrew_core'])}. The patch prepends {code('-Wl,-z,now')} "
        f"to Linux {code('-shared')} links through Brew’s C/C++ compiler shim. " + " · ".join(pin_links),
        f"- Each lane started with an empty Cellar. {code('brew install --formula --build-from-source --include-test --verbose FORMULA')} "
        f"built the target. Dependencies were eligible for bottles. Each successful build was followed by the keg inventory, "
        f"{code('brew test --verbose FORMULA')} and {code('brew linkage --test FORMULA')}. Brew auto-updates, analytics and API installation were disabled.",
        "The runner checked both Git revisions at setup. Target receipts identify source installs, and the setup pin verifies "
        "core provenance when an early receipt leaves the tap revision blank.",
        "- The original colo1 round ran up to four disposable Docker containers with three build jobs each. "
        "The continuation rounds ran up to three build containers, with four build jobs for heavy formulae and three for the others. "
        "Two slots were available for heavy formulae, leaving a third for lighter work. When prefetch succeeded, "
        "the lanes used a common read-only download seed and network-disabled containers. Bridged pairs were used for "
        "failed prefetches and public network requirements. Each attempt records host, network, exits, logs and available receipts.",
        "Selected colo2 builds used " + " or ".join(map(str, build_jobs(rows, "colo2"))) + " build jobs per container. "
        "Each stock/patched comparison uses two lanes on the same host.",
        f"- The RELRO scan covers regular ELF shared objects in the source-built keg. {code('readelf -W -h -l -d')} "
        "reports full RELRO when both GNU_RELRO and immediate binding are present, partial RELRO "
        "when only the segment is present, and none when the segment is absent. The counts include loadable modules "
        "and private DSOs. A matching path identifies the same keg-relative filename on both sides.",
        "",
    ]
    if reused_stock:
        parts += ["The final round reused complete colo1 stock lanes at the same pins for " + ", ".join(reused_stock) + ".", ""]
    parts += [
        "## Totals",
        "",
        "| Primary host | Formulae | Both build verdicts | Both build | All six commands returned | All six pass | Paired RELRO inventories |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for host in ("colo2", "colo1", "unassigned"):
        h = counts["by_host"].get(host, Counter())
        parts.append(f"| {host if host != 'unassigned' else 'No primary build'} | {h['formulae']} | {h['terminal_build_pairs']} | "
                     f"{h['successful_build_pairs']} | {h['all_six_commands_terminal']} | {h['all_six_commands_pass']} | {h['paired_relro_inventories']} |")
    parts.append(f"| **Combined** | {len(rows)} | {counts['terminal_build_pairs']} | {counts['successful_build_pairs']} | "
                 f"{counts['all_six_commands_terminal']} | {counts['all_six_commands_pass']} | {counts['paired_relro_inventories']} |")
    parts += [
        "",
        f"**{counts['non_infrastructure_build_pairs']}** build pairs reached verdicts after excluding install failures attributed "
        "to interrupted fetches or download and host errors. The command table includes those errors as failures.",
        "",
        "| Lane | Stage | OK | Failed | Interrupted | Unrun |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for side in SIDES:
        for stage in STAGES:
            c = counts["stage_counts"][side][stage]
            parts.append(f"| {side} | {stage} | {c['ok']} | {c['fail']} | {c['interrupted']} | {c['not_run']} |")
    parts += ["", "| Paired inventories | Partial RELRO | Full RELRO | No RELRO |", "| --- | ---: | ---: | ---: |"]
    for side in SIDES:
        c = counts["paired_dso_relro"][side]
        parts.append(f"| {side} | {c['partial']} | {c['full']} | {c['none']} |")
    parts += [
        "",
        f"**{counts['path_transitions']['partial -> full']}** matching paths moved from partial to full RELRO, "
        f"across **{counts.get('formulae_with_partial_to_full', 0)}** formulae.",
        "",
        "| Keg-relative path transition | Count |",
        "| --- | ---: |",
    ]
    for transition, count in sorted(counts["path_transitions"].items()):
        parts.append(f"| {transition.replace(' -> ', ' → ')} | {count} |")
    gcc = next(row for row in rows if row["formula"] == "gcc")
    if gcc["primary_attempt"] == "resume" and gcc["verdict"] == "pass" and gcc["paired_relro_valid"] and all(
        gcc["relro"][side]["partial"] > 0 and gcc["relro"][side]["full"] == gcc["relro"][side]["none"] == 0
        for side in SIDES
    ):
        gcc_attempt = primary_attempt(gcc)
        parts += [
            "",
            f"GCC passed all six commands. All {gcc['relro']['patched']['partial']} shared objects had partial RELRO on both pins. "
            "The build log shows GCC using its own bootstrap compiler for shared runtime links, including libgcc and "
            "libstdc++. Those commands run outside Brew’s compiler shim. " + " · ".join(links(gcc_attempt)),
        ]
    parts += ["", "## Patched-side failures", ""]
    if unresolved:
        parts += [f"{unresolved} patched command failures across all attempts have unresolved attribution or a missing stock comparison.", ""]
    recovered = sorted({row["formula"] for row, _ in reviewed
                        if all(row["status"][side][stage] == "ok" for side in SIDES for stage in STAGES)})
    if recovered:
        parts += ["Later paired runs passed all six commands for " + ", ".join(map(code, recovered)) + ".", ""]
    for row, failure in reviewed:
        attempt = next(a for a in row["attempts"] if a["attempt"] == failure["attempt"] and a["host"] == failure["host"])
        references = links(attempt) + [f"[diagnostic log]({path})" for path in failure.get("diagnostic_logs", [])]
        parts.append(f"- **{row['formula']}** · {failure['host']} · {failure['attempt']} · {failure['stage']} · "
                     f"**{failure['classification'].replace('_', ' ')}**. {failure['explanation']} {' · '.join(references)}")
        for side in SIDES:
            for message in (failure.get(side + "_error") or "").splitlines():
                parts.append(f"  - {side.capitalize()} {code(message)}")
    parts += [
        "",
        "## Formula-by-formula results",
        "",
        f"Commands are shown as build / {code('brew test')} / {code('brew linkage --test')}. "
        "RELRO counts are partial / full / none. — indicates an unrun stage or unavailable inventory. "
        "STOP indicates an interrupted command. Host and logs identify the selected paired attempt. "
        "The JSON retains earlier attempts, including single-lane results.",
        "",
        "| # | Install rank | Formula | 30-day installs | Host | Verdict | Stock commands | Patched commands | Stock RELRO | Patched RELRO | Logs |",
        "| ---: | ---: | --- | ---: | --- | --- | --- | --- | ---: | ---: | --- |",
    ]
    for row in rows:
        commands = [" / ".join(STATUSES[row["status"][side][stage]] for stage in STAGES) for side in SIDES]
        scans = [" / ".join(str(row["relro"][side][k]) for k in RELRO) if row["relro"][side] is not None else "—" for side in SIDES]
        attempt = primary_attempt(row)
        parts.append(f"| {row['sample_rank']} | {row['analytics_rank']} | {row['formula']} | {row['install_events_all_platforms']:,} | "
                     f"{row['host'] or '—'} | {VERDICTS[row['verdict']]} | {' | '.join(commands + scans)} | "
                     f"{' · '.join(links(attempt, ('fetch', *SIDES))) or '—'} |")
    parts += ["", "## Coverage and cleanup", ""]
    if end_reason:
        parts += [end_reason, ""]
    for state in ("incomplete", "infrastructure", "unresolved"):
        names = [code(row["formula"]) for row in rows if row["verdict"] == state]
        if names:
            parts += [f"**{VERDICTS[state]} ({len(names)})** · {', '.join(names)}", ""]
    gaps = [(r["formula"], side) for r in rows for side in SIDES
            if r["status"][side]["build"] == "ok" and not r["source_receipts_verified"][side]]
    if gaps:
        parts += ["The source-build command returned success and the target receipt was unavailable or incomplete for "
                  + ", ".join(f"{code(formula)} ({side})" for formula, side in gaps) + ".", ""]
    mismatches = [r["formula"] for r in rows if r["matching_dependency_receipts_on_success"] is False]
    if mismatches:
        parts += ["Dependency receipts differed between the selected lanes for " + ", ".join(map(code, mismatches))
                  + ". Both receipt sets are recorded in the JSON.", ""]
    non_bottled = []
    for row in rows:
        attempt = primary_attempt(row)
        for side in SIDES:
            dependencies = lane_of(attempt, side).get("dependency_receipts", {})
            non_bottled.extend((row["formula"], side, path) for path, receipt in dependencies.items()
                               if receipt.get("poured_from_bottle") is False)
    if non_bottled:
        parts += ["Receipts report source-installed dependencies in the following primary lanes.", ""]
        parts.extend(f"- {code(formula)} ({side}) used {code(path.removesuffix('/INSTALL_RECEIPT.json'))}."
                     for formula, side, path in non_bottled)
        parts.append("")
    guard = metadata["colo1_guard"]
    if guard:
        parts += [f"Colo1’s lowest logged free-space readings were {guard['minimum_sampled_root_gib']:.2f} GiB on / "
                  f"and {guard['minimum_sampled_work_gib']:.2f} GiB on /work. The runner logged "
                  f"{guard['disk_guard_observations']} guard observations across all runner processes. The earlier continuation held starts below "
                  "30 GiB on / or 60 GiB on /work, or above 85 °C CPU package temperature. It allowed up to two continuous "
                  "hours for disk space to recover. The final round held starts below 15 GiB on / or 60 GiB on /work, or above "
                  "85 °C CPU package temperature, and waited for recovery within the wall-clock budget. The runner used a read-only Docker root and put the writable Homebrew "
                  "prefix, bottle staging, kegs and temporary directories in disposable workspaces on /work.", ""]
    parts.append("The results cover the commands and load paths exercised by the pinned formula recipes. "
                 "The inventories include formulae that call other linkers and formulae that bundle prebuilt components.")
    if final and (ROOT / "logs/colo1/cleanup-r3.log.gz").is_file():
        repair_log = ROOT / "logs/colo1/runner-r3-repair.log.gz"
        repair_link = "[colo1 Ollama retry](logs/colo1/runner-r3-repair.log.gz) · " if repair_log.is_file() else ""
        parts += ["", "The study containers, image, kegs and build caches were removed from colo1 after their results and logs were saved.",
                  "", "[colo1 final-round log](logs/colo1/runner-r3.log.gz) · "
                  + repair_link +
                  "[colo1 final-round cleanup](logs/colo1/cleanup-r3.log.gz) · [colo1 continuation log](logs/colo1/runner-resume.log.gz) · "
                  "[colo1 continuation cleanup](logs/colo1/cleanup-resume.log.gz) · "
                  "[colo1 original runner log](logs/colo1/runner.log.gz) · [colo1 original cleanup](logs/colo1/cleanup.log.gz) · "
                  "[colo2 runner log](logs/colo2/supervisor.log.gz) · [colo2 cleanup verification](logs/colo2/cleanup.log.gz)"]
    return "\n".join(parts) + "\n"


def write(path, contents):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(contents)
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--reason", default="")
    args = parser.parse_args()
    data = merge(json.loads(RESULTS.read_text()))
    data["totals"] = totals(data["formulae"])
    metadata = data["metadata"]
    metadata["colo1_guard"] = host_samples()
    metadata.update(generated=datetime.now(timezone.utc).isoformat(timespec="seconds"), final=args.final, end_reason=args.reason)
    write(RESULTS, json.dumps(data, indent=2) + "\n")
    write(ROOT / "RESULTS.md", build_report(data, args.final, args.reason))
    print(json.dumps(data["totals"], indent=2))


if __name__ == "__main__":
    main()
