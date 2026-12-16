import csv
import json
import re

from run_trial import COHORT, HERE, LTS, SOURCES

CENSUS = "6a0486617d5d729539fa0f9c561cb685bfe1d11e"
BASE = "f027e4b41890678acc0cbb652e75b9a3b48b9726"
PATCH = "7b0c1965c4937fbe85395267a65b40852afec72c"
ARMS = ("stock", "now")
SKIPPED = {
    "expo-modules-macros": "SwiftPM executable",
    "vercel": "CLI executable",
    "koffi": "CNoke and CMake",
    "@duckdb/node-bindings": "pnpm workspace and separately distributed DuckDB engine",
    "@lydell/node-pty": "Redistribution of Microsoft's node-pty. Wrapper checkout has no native source or suite.",
}

def records(category):
    paths = sorted((HERE / "logs" / category).glob("*/result.json"))
    return {p.parent.name: json.loads(p.read_text()) for p in paths}

def suite_status(stage):
    return stage.get("suite", {}).get("status", "—")

def build_status(stage):
    if "build" not in stage:
        return "—"
    return "pass" if stage["build"]["rc"] == 0 else "fail"

def addon_binaries(stage):
    helpers = {"canvas-postbuild.node", "test_extension.node"}
    return [b for b in stage.get("binaries", ()) if b["path"].rsplit("/", 1)[-1] not in helpers]

def load_status(stage, version):
    rows = [x["loads"].get(version) for x in addon_binaries(stage)]
    rows = [x for x in rows if x]
    if not rows:
        return "build failed" if build_status(stage) == "fail" else "—"
    return "fail" if any(x["rc"] for x in rows) else "pass"

def relro(stage):
    flags = {"absent" if not b["gnu_relro"] else "full" if b["bind_now"] else "partial"
             for b in addon_binaries(stage)}
    return ", ".join(sorted(flags)) or "—"

def pair(stages, summarize):
    return " / ".join(summarize(stages.get(arm, {})) for arm in ARMS)

def supplement_totals(outcomes):
    deltas = []
    pairs = both_pass = both_fail = 0
    for package in outcomes.values():
        for binary in package["binaries"]:
            for version, check in binary["loads"].items():
                pairs += 1
                lazy, now = check["lazy"], check["now"]
                if not lazy["rc"] and not now["rc"]:
                    both_pass += 1
                elif lazy["rc"] and now["rc"]:
                    both_fail += 1
                elif not lazy["rc"] and now["rc"]:
                    deltas.append({"package": package["source"], "version": package["version"],
                                   "file": binary["path"], "node": version, "symbol": now["undefined_symbol"],
                                   "jump_slot": now.get("is_jump_slot"), "node_exports": now.get("node_exports_symbol"),
                                   "lazy_log": lazy["log"], "now_log": now["log"]})
    return {"packages": sum(bool(value["binaries"]) for value in outcomes.values()),
            "addon_files": sum(len(value["binaries"]) for value in outcomes.values()),
            "partial_relro": sum(b["gnu_relro"] and not b["bind_now"]
                                 for value in outcomes.values() for b in value["binaries"]),
            "runtime_pairs": pairs, "both_pass": both_pass, "both_fail": both_fail,
            "lazy_pass_now_fail": deltas, "lazy_fail_now_pass": pairs - both_pass - both_fail - len(deltas)}

def recover_stock(builds):
    for case, addon in [("bufferutil", "bufferutil"), ("utf-8-validate", "validation")]:
        if case in builds:
            continue
        log = HERE / "logs/packages" / case
        build = log / "stock-build.log"
        elfs = list((log / "stock").glob("*.elf.txt"))
        if not build.exists() or not elfs or "gyp info ok" not in build.read_text():
            continue
        elf = elfs[0].read_text()
        suite = log / "stock-test.log"
        trace = log / "stock-test.dlopen.jsonl"
        artifact = f"build/Release/{addon}.node"
        events = [json.loads(line) for line in trace.read_text().splitlines()] if trace.is_file() else []
        matched = any(row["ok"] and row["path"].endswith("/" + artifact) for row in events)
        passing = re.search(r"(?m)^\s*(\d+) passing", suite.read_text()) if suite.is_file() else None
        status = "pass" if matched and passing and " failing" not in suite.read_text() else "unfinished"
        stock = {"build": {"rc": 0, "log": str(build.relative_to(HERE))},
                 "suite": {"status": status, "passing": int(passing[1]) if passing else None,
                           "log": str(suite.relative_to(HERE))}, "binaries": []}
        observed = {}
        prefix = f"stock-{addon}-"
        for load_log in sorted(log.glob(prefix + "*.load.log")):
            version = load_log.name.removeprefix(prefix).removesuffix(".load.log")
            if f'"node":"v{version}"' not in load_log.read_text():
                continue
            result = {"rc": 0, "log": str(load_log.relative_to(HERE)), "abi_mismatch": False}
            force_log = log / f"{prefix}{version}.forced-now.log"
            if force_log.is_file() and f'"node":"v{version}"' in force_log.read_text():
                result["forced_now"] = {"rc": 0, "log": str(force_log.relative_to(HERE))}
            observed[version] = result
        stock["binaries"].append({"path": artifact, "gnu_relro": "GNU_RELRO" in elf,
                                  "bind_now": "BIND_NOW" in elf, "loads": observed})
        builds[case] = {"source": SOURCES[case], "configuration": COHORT[case],
                        "headers": COHORT[case]["headers"], "arms": {"stock": stock},
                        "stage": "stock completed before disk gate paused candidate launch",
                        "partial_snapshot": True}

def main():
    builds = records("packages")
    recover_stock(builds)
    published = records("published")
    suites = records("published-suites")
    supplemental = supplement_totals(published)
    suite_totals = {mode: sum(x["cases"].get(mode, {}).get("status") == "pass" for x in suites.values())
                    for mode in ("lazy", "eager")}
    disk = json.loads((HERE / "inputs/disk-status.json").read_text())
    with (HERE / "inputs/npm-cohort.csv").open() as manifest:
        census = list(csv.DictReader(manifest))
    total = {side: {"builds": 0, "suites": 0, "old_loads": 0, "lts_loads": 0, "addons": 0, "full_relro": 0}
             for side in ARMS}
    paired_builds = paired_suites = 0
    candidate_only = []
    hardened_files = 0
    unchanged_imports = 0
    for key, record in builds.items():
        sides = record.get("arms", {})
        first = {b["path"]: b for b in addon_binaries(sides.get("stock", {}))}
        for second in addon_binaries(sides.get("now", {})):
            stock = first.get(second["path"])
            if not stock:
                continue
            hardened_files += stock["gnu_relro"] and not stock["bind_now"] and second["gnu_relro"] and second["bind_now"]
            if "undefined" in stock and "undefined" in second:
                unchanged_imports += stock["undefined"] == second["undefined"] and stock["needed"] == second["needed"]
            for version, after in second["loads"].items():
                before = stock["loads"].get(version)
                if before and not before["rc"] and after["rc"]:
                    candidate_only.append({"name": record["source"]["name"], "headers": record["headers"],
                                           "variant": record.get("variant") or key.partition("--")[2] or None, "node": version,
                                           "addon": second["path"], "stock": before, "now": after})
    primary_rows = []
    supplemental_rows = []
    for row in census:
        name = row["name"]
        case = name.replace("/", "__")
        plan = COHORT.get(case)
        if plan:
            source = SOURCES[case]
            source_link = f"https://github.com/{source['repo']}/tree/{source['revision']}"
            stages = builds.get(case, {}).get("arms", {})
            earliest = plan["old"] + ("*" if plan.get("floor") else "")
            oldest = builds.get(case + "--old-abi", {}).get("arms", stages)
            suite_stages = stages
            for variant, config in plan.get("variants", {}).items():
                retry = builds.get(case + "--" + variant, {}).get("arms", {})
                if config.get("test_variant") and all("suite" in retry.get(side, {}) for side in ARMS):
                    suite_stages = retry
            paired_builds += all(build_status(stages.get(side, {})) == "pass" for side in ARMS)
            paired_suites += all(suite_status(suite_stages.get(side, {})) == "pass" for side in ARMS)
            for side, values in total.items():
                stage = stages.get(side, {})
                values["builds"] += build_status(stage) == "pass"
                values["suites"] += suite_status(suite_stages.get(side, {})) == "pass"
                values["old_loads"] += load_status(oldest.get(side, {}), plan["old"]) == "pass"
                values["lts_loads"] += load_status(stage, LTS) == "pass"
                values["addons"] += len(addon_binaries(stage))
                values["full_relro"] += sum(b["gnu_relro"] and b["bind_now"] for b in addon_binaries(stage))
            primary_rows.append(f"| {row['rank']} | [{name} {row['version']}]({source_link}) | "
                                f"{earliest} | {pair(stages, build_status)} | {pair(suite_stages, suite_status)} | "
                                f"{pair(oldest, lambda a: load_status(a, plan['old']))} | "
                                f"{pair(stages, lambda a: load_status(a, LTS))} | {pair(stages, relro)} |")
        if case in published:
            files = published[case]["binaries"]
            both = sorted({version for b in files for version, check in b["loads"].items()
                           if not check["lazy"]["rc"] and not check["now"]["rc"]})
            status = suites.get(case, {}).get("cases", {})
            suite_pair = " / ".join(status.get(mode, {}).get("status", "—") for mode in ("lazy", "eager"))
            supplemental_rows.append(f"| {name} {row['version']} | {len(files)} | {', '.join(both) or '—'} | {suite_pair} |")
    result = {"census_commit": CENSUS, "base": BASE, "patch": PATCH, "current_lts": LTS,
              "primary_cohort": COHORT, "screened_elsewhere": SKIPPED, "disk": disk, "census": census,
              "source_builds": builds, "source_build_totals": total, "paired_builds": paired_builds,
              "paired_suites": paired_suites, "hardened_file_pairs": hardened_files,
              "file_pairs_with_unchanged_imports_and_needed": unchanged_imports,
              "candidate_only_load_failures": candidate_only, "published": published, "published_totals": supplemental,
              "published_suites": suites, "published_suite_totals": suite_totals}
    (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    lines = ["# Linux x64 glibc npm addon full RELRO trial", "",
             f"**{disk['verdict']}**. {disk['statement']}", "",
             "## Source builds", "",
             "| Measurement | Stock | Patched |", "| --- | ---: | ---: |"]
    for key, label in [("builds", "Successful package builds"), ("suites", "Passing suites with the rebuilt addon traced"),
                       ("old_loads", "Packages loading at the listed oldest runtime"), ("lts_loads", f"Packages loading on Node {LTS}"),
                       ("addons", "Built addon files scanned"), ("full_relro", "Built addon files with full RELRO")]:
        lines.append(f"| {label} | {total['stock'][key]} | {total['now'][key]} |")
    lines += ["", f"{len(COHORT)} packages planned, {paired_builds} paired builds completed and {paired_suites} paired suites passed. "
              f"{hardened_files} paired files moved from partial to full RELRO. "
              f"{unchanged_imports} matched file pairs retained the same imported symbol names and DT_NEEDED entries. "
              f"I observed {len(candidate_only)} native load {'failure' if len(candidate_only) == 1 else 'failures'} specific to the patched builds.",
              "", "| Census rank | Release source | Oldest runtime | Build | Suite | Oldest load | LTS load | RELRO |",
              "| ---: | --- | --- | --- | --- | --- | --- | --- |", *primary_rows, "",
              "Pairs read stock / patched. A dash marks a check without a result. An asterisk marks an older test runtime inferred from release CI or a native ABI floor because the package has no engines.node declaration. The exact rationale is in [cohort.json](cohort.json). ABI-bound projects have separate old-runtime source builds in the plan.", "",
              "- The suite column uses project tests on Node 26.15.0. Sharp uses its upstream test-unit script. For Canvas I raised Mocha's per-test timeout after the stock registerFont case timed out. Both repeated Canvas suites passed. [Canvas stock run](logs/packages/canvas/stock-test.log) · [Repeat](logs/packages/canvas--font-retry/result.json)",
              "- zstd passed 19 tests in both source arms. Its release-environment assertion expected glibc 2.28 and failed in both arms on glibc 2.41. [Stock suite](logs/packages/@mongodb-js__zstd/stock-test.log) · [Patched suite](logs/packages/@mongodb-js__zstd/now-test.log)",
              "- node-liblzma's initial source suite lacked generated WASM assets. I staged the release's WASM and glue, ran the upstream inline generator, and built the workspace packages. Both repeats passed 492 core, 214 tar-xz and 64 nxz tests, with three tar-xz skips per arm. The native addon links to the system liblzma in this trial. [Workspace retry](logs/packages/node-liblzma--workspace-retry/result.json)",
              "- Datadog pprof's Node 16.0.0 source builds failed in both arms because those V8 headers lack ProfilerId and CpuProfiler::Start and Stop. Both better-sqlite3 builds with Node 22.0.0 headers exited on SIGSEGV on that runtime. Each package passed its suite and loaded in both arms on the current LTS. [pprof old headers](logs/packages/@datadog__pprof--old-abi/result.json) · [better-sqlite3 old headers](logs/packages/better-sqlite3--old-abi/result.json)",
              "- SQLite's LTS-header build crashed on Node 20.17.0 in both arms. Rebuilding against the 20.17.0 headers let both variants load on 20.17.0 and on the current LTS. [Original pair](logs/packages/sqlite3/result.json) · [Oldest-header pair](logs/packages/sqlite3--old-abi/result.json)",
              "- The node-gyp suite passed 116 tests with six pending after setting IPv4-first hostname resolution inside the container. The first run recorded six loopback connection refusals. The suite's hello addon shows GNU_RELRO and BIND_NOW. [Passing suite](logs/node-gyp-test.log) · [Default DNS run](logs/diagnostics/node-gyp-test-default-dns.log) · [Hello ELF](logs/node-gyp-hello.elf.txt)", "",
              "## Published binaries", "",
              f"I opened {supplemental['addon_files']} published Linux x64 glibc addon files from {supplemental['packages']} packages. "
              f"{supplemental['partial_relro']} files had partial RELRO. "
              f"Both modes loaded in {supplemental['both_pass']} of {supplemental['runtime_pairs']} file/runtime pairs, and both failed in {supplemental['both_fail']}. "
              f"{len(supplemental['lazy_pass_now_fail'])} loaded lazily and failed with eager binding. "
              "These counts include deliberate cross-ABI probes. The table lists runtimes where at least one published file loaded in both modes.", "",
              "| Release | Addons scanned | Node versions with a load in both modes | Suite lazy / eager |",
              "| --- | ---: | --- | --- |", *supplemental_rows, "",
              f"Existing upstream suites passed with the published addon traced in {suite_totals['lazy']} lazy runs and {suite_totals['eager']} eager runs. The test preload applies eager binding to the addon alone on Node {LTS}.", "",
              "## Binding failures", "",
              "- LMDB 3.5.12's ABI 115 fast V8 variant was rebuilt with Node 20.18.0 headers. Both links loaded on Node 20.20.0. On Node 26.15.0, the stock link opened successfully and the patched link failed on _ZN2v813CFunctionInfoC2ERKNS_9CTypeInfoEjPS2_. Forcing eager binding on the stock link reproduced the patched error. This JUMP_SLOT relocation points to the three-argument v8::CFunctionInfo constructor. Node 26 exports the overload with an additional Int64Representation argument. LMDB calls CFunction::Make when enableDirectV8 requests the fast path. [Paired fast V8 build](logs/packages/lmdb--fast-v8/result.json) · [LMDB source](https://github.com/kriszyp/lmdb-js/blob/0c726b78c3119c96097d39f9deaa94ec8a3fa2e3/src/v8-functions.cpp)",
              "- Published LMDB ABI 115 and 127 files showed the same cross-ABI failure on Node 26.15.0. The normal package loader rejects unmatched ABI tags and selects node.napi.glibc.node on that runtime. A real LMDB write and read succeeded in both modes through the package loader. The generic source pair also loaded on both runtimes and passed its suite. [Published probes](logs/published/lmdb/result.json) · [Package loader trace](logs/diagnostics/lmdb-wrapper.log) · [Paired generic build](logs/packages/lmdb/result.json)",
              "- Parcel watcher 2.6.0 already failed on its declared Node 10.0.0 minimum. The stock rebuild reached initialization and failed on napi_add_finalizer. The patched rebuild and stock with LD_BIND_NOW=1 failed at dlopen on napi_call_threadsafe_function. Node 10.0.0 lacks that JUMP_SLOT import. Both source builds loaded on Node 10.16.3 and 26.15.0, and each passed 143 upstream tests on the LTS. The published file showed the same load results. [Paired source data](logs/packages/@parcel__watcher/result.json) · [Published probes](logs/published/@parcel__watcher/result.json)",
              "- The separately downloaded RE2 ABI 127 release asset matched an input string on Node 22.22.2 under both binding modes. The published-file table uses the census ABI 147 file for RE2. [ABI 127 probe](logs/diagnostics/re2-abi127.log)",
              "- A published SQLite suite run that started lazy completed its first arm and timed out in its eager arm. Reversing the order produced passing suites in both modes. The isolated parallel-insert test timed out twice in each mode. Each mode loaded the addon successfully. [Lazy-first run](logs/diagnostics/sqlite3-lazy-first/result.json) · [Eager-first run](logs/published-suites/sqlite3/result.json) · [Parallel-insert checks](logs/diagnostics/sqlite3-parallel.log)",
              "", "## Inputs and scope", "",
              f"- I ranked the Linux x64 glibc entries by census npm download counts. The trial patch adds linker flags to Linux loadable-module targets. [Census](https://github.com/DicksonWu654/hardening-census/blob/{CENSUS}/reports/packages-npm.csv) · [Ranked rows](inputs/npm-cohort.csv) · [Source pins](inputs/sources.json) · [Patch](patch.diff)",
              f"- Debian trixie, glibc 2.41, GCC 14.2.0, node-gyp 13.2.0 at {BASE}, and Node {LTS} Lithium. Source pairs share their package dependency install. readelf -Wl checks GNU_RELRO and readelf -Wd checks BIND_NOW. Each load opens the native file in a fresh Node process. [Toolchain log](logs/bootstrap.log) · [Runtime releases](https://nodejs.org/dist/index.json)",
              "- The published-binary screen uses the same ELF in both modes and measures loader behavior. The Node 6 and 8 probes use LD_BIND_NOW because those releases expose no dlopen flags. All Node execution took place inside Docker. [Node's default loader flags](https://github.com/nodejs/node/blob/v26.15.0/src/node_binding.h#L137)",
              "- The source table counts Node-loadable production addons. Canvas's post-build target and better-sqlite3's SQLite test extension have their own ELF logs.",
              "- Expo modules macros and Vercel ship executables. Koffi uses CMake. The DuckDB source build needs its pnpm workspace and a separate engine. The @lydell/node-pty release redistributes Microsoft's native source. Both are in the published-binary checks.",
              f"- The build floor was 85 GiB. The last observed available space was {disk['available_gib']:.2f} GiB. [Disk checks](logs/run.log) · [Machine-readable results](results.json)",
              ""]
    (HERE / "RESULTS.md").write_text("\n".join(lines))

if __name__ == "__main__":
    main()
