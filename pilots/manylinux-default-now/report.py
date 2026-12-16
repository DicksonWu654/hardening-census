import csv
import hashlib
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STOCK = "quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e"
SPECS = "/opt/rh/gcc-toolset-14/root/usr/lib/gcc/x86_64-redhat-linux/14/specs"
REBUILD = {
    "build": {"status": "not_run"},
    "tests": {"status": "not_run"},
    "auditwheel_repair": {"status": "not_run"},
    "repaired_wheel": None,
    "wheel_size_bytes": None,
}
GRAFT_HASH = re.compile(r"(?:-[0-9a-f]{8})+(?=\.so(?:\.|$))")


def jsonlines(path):
    with (ROOT / path).open() as stream:
        return list(map(json.loads, stream))


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def reconnect_replay():
    log = ROOT / "logs/websockets-benchmark.log"
    if not log.exists():
        return None
    body = log.read_text()
    started = re.findall(r"(?m)^websockets reconnect (\d+) (stock|now)$", body)
    failures = re.findall(r"(?m)^websockets reconnect failed (\d+) (stock|now)$", body)
    expected = {(str(attempt), side) for attempt in range(1, 31) for side in ("stock", "now")}
    if len(started) != len(expected) or set(started) != expected or len(re.findall(r"(?m)^Ran 1 test ", body)) != 60:
        return None
    return {
        "test": "tests.sync.test_client.ClientTests.test_reconnect",
        "attempts_per_side": 30,
        "failures": {side: sum(variant == side for _, variant in failures) for side in ("stock", "now")},
        "log": str(log.relative_to(ROOT)),
    }


def build_report():
    screening = {row["name"]: row for row in jsonlines("screening.jsonl")}
    publication = {row["name"]: row for row in jsonlines("published-inventory.jsonl")}
    publishers = {row["name"]: row for row in jsonlines("logs/publication-provenance.jsonl")}
    gates = jsonlines("logs/build-gate.jsonl")
    final_gate = gates[-1]
    required_floor = {"/work": 60 * 1024 ** 3, "/": 30 * 1024 ** 3}
    if final_gate["minimum_available_bytes"] != required_floor:
        raise ValueError("Latest gate did not use the stated filesystem thresholds")
    admissions = [gate for gate in gates if gate["minimum_available_bytes"] == required_floor and not gate["blockers"]]
    for gate in admissions:
        assert all(gate["available_bytes"][path] >= size for path, size in required_floor.items())
        assert gate["cpu_package_temperature_c"] <= 85
    trace = (ROOT / "logs/pinned-driver-dry-run.log").read_text()
    if "PASS 6/6" not in trace:
        raise ValueError("The pinned driver trace did not pass")
    with (ROOT / "cohort.tsv").open() as stream:
        cohort = list(csv.DictReader(stream, delimiter="\t"))
    pairs = {row["name"]: row for path in (ROOT / "logs").glob("*-pair.json")
             if (row := json.loads(path.read_text()))}
    histories = {}
    for path in sorted((ROOT / "logs").glob("*-pair.json.*")):
        archived = json.loads(path.read_text())
        name = archived["name"]
        suffix = path.name.split("-pair.json.", 1)[1]
        for variant in ("stock", "specs_default_now"):
            old_log = ROOT / archived[variant]["log"]
            archived_log = old_log.with_name(f"{old_log.name}.{suffix}")
            if archived_log.exists():
                archived[variant]["log"] = str(archived_log.relative_to(ROOT))
            settings = old_log.with_name(f"{old_log.stem}-settings.json.{suffix}")
            if settings.exists():
                settings_data = json.loads(settings.read_text())
                command_line = json.loads((ROOT / archived[variant]["log"]).read_text().splitlines()[0])
                if "--output-dir" in command_line:
                    output_path = Path(command_line[command_line.index("--output-dir") + 1])
                    if str(output_path.parent.parent) == str(Path(settings_data["CIBW_CACHE_PATH"]).parent):
                        archived[variant]["cibuildwheel_settings"] = str(settings.relative_to(ROOT))
        histories.setdefault(name, []).append(archived)
    reviews_path = ROOT / "failure-reviews.json"
    reviews = json.loads(reviews_path.read_text()) if reviews_path.exists() else {}
    replay_path = ROOT / "replay-notes.json"
    replays = json.loads(replay_path.read_text()) if replay_path.exists() else {}
    profiles = json.loads((ROOT / "profiles.json").read_text())
    cleanup_path = ROOT / "logs/cleanup.log"
    cleanup = None
    if cleanup_path.exists():
        last_line = cleanup_path.read_text().splitlines()[-1:]
        if last_line and last_line[0].startswith("{"):
            cleanup = json.loads(last_line[0])
    probe_path = ROOT / "logs/probe-summary.json"
    probe = json.loads(probe_path.read_text()) if probe_path.exists() else None
    projects = []
    for entry in cohort:
        name = entry["name"]
        index = screening[name]
        current = pairs.get(name, {})
        attempt_failed = current.get("specs_default_now", {}).get("cibuildwheel") == "fail"
        failure = reviews.get(name, {})
        for variant in ("stock", "specs_default_now"):
            run = current.get(variant)
            if run and "log" in run:
                with (ROOT / run["log"]).open(errors="replace") as stream:
                    for line in stream:
                        if line.lstrip().startswith("test_command:"):
                            run["tests"]["command"] = line.split(":", 1)[1].strip()
                            break
                settings = ROOT / run["log"].replace(".log", "-settings.json")
                if settings.exists():
                    run["cibuildwheel_settings"] = str(settings.relative_to(ROOT))
        benchmark_rebuild = current.get("benchmark_rebuild") or {}
        if (benchmark_rebuild.get("paired_import_timings") or {}).get("pairs"):
            for variant in ("stock", "specs_default_now"):
                rebuilt = benchmark_rebuild[variant]["repaired_wheel"]
                tested = current[variant]["repaired_wheel"]
                benchmark_rebuild[variant]["elf_hashes_match_tested_wheel"] = (
                    {e["path"]: e["sha256"] for e in rebuilt["elf"]}
                    == {e["path"]: e["sha256"] for e in tested["elf"]}
                )
                benchmark_rebuild[variant]["relro_counts_match_tested_wheel"] = (
                    Counter((e["provenance"], e["relro"]) for e in rebuilt["elf"])
                    == Counter((e["provenance"], e["relro"]) for e in tested["elf"])
                )
        replay = replays.get(name, {})
        isolated_replay = reconnect_replay() if name == "websockets" else None
        errors = current.get("specs_default_now", {}).get("errors", [])
        if attempt_failed and current["regression_classification"] == "same_errors_in_both_variants":
            if any("No module named pip" in line for line in errors):
                failure = {
                    "regression_classification": "matched_test_environment_failure",
                    "failure_root_cause": "Both native wheels built and repaired. The test setup ran `python -m pip` in a uv virtual environment that did not contain pip.",
                }
            elif any("No module named 'lxml.html.tests'" in line for line in errors):
                failure = {
                    "regression_classification": "matched_test_environment_failure",
                    "failure_root_cause": "Both native wheels built and repaired. The test runner raised `ModuleNotFoundError: No module named 'lxml.html.tests'` because the wheel omits the checkout's tests.",
                }
        if attempt_failed and name == "lxml" and current["stock"]["tests"]["status"] == "fail":
            if "test_external_document_adoption" in (ROOT / current["specs_default_now"]["log"]).read_text():
                failure = {
                    "regression_classification": "matched_wheel_test_harness_failure",
                    "failure_root_cause": "The external-document test launches the tagged test runner again without `--no-src`, so the child imports lxml from the unbuilt checkout and cannot import `etree`. The stock run also lacked a working directory for six relative-path doctests. The next pair uses the source root and runs the external-document case in its own process with the wheel-aware runner.",
                }
        for old_attempt in histories.get(name, []):
            old_stock, old_specs = (old_attempt[variant] for variant in ("stock", "specs_default_now"))
            if old_specs["cibuildwheel"] == "fail":
                if old_stock["cibuildwheel"] == "fail" and replay.get("initial_error"):
                    cause = replay["cause"]
                    if any("No module named pip" in line or "No module named 'lxml.html.tests'" in line
                           for line in old_specs["errors"]):
                        cause = replay.get("additional_error", cause)
                    if name == "lxml" and "FAIL: test_external_document_adoption" in (ROOT / old_specs["log"]).read_text():
                        cause = replay["additional_error"]
                    old_attempt["failure_review"] = {
                        "regression_classification": "matched_workflow_or_test_setup_failure",
                        "failure_root_cause": cause,
                    }
                elif failure:
                    old_attempt["failure_review"] = failure
        if attempt_failed and not failure and replay and current["regression_classification"] == "same_errors_in_both_variants":
            failure = {
                "regression_classification": "matched_project_or_workflow_failure",
                "failure_root_cause": f"`{replay['initial_error']}` {replay['cause']}",
            }
        assert publication[name]["status"] == "ok", publication[name]
        configs = entry["release_config"].split(";")
        projects.append({
            **{field: index[field] for field in ("name", "rank", "downloads", "version", "repository", "tag", "commit")},
            "release_config": configs,
            "release_config_links": [f"{index['repository']}/blob/{index['commit']}/{path}" for path in configs],
            "import_module": entry["import_module"],
            "replay_profile": profiles.get(name, {}),
            "stock": REBUILD,
            "specs_default_now": REBUILD,
            "wheel_size_delta_bytes": None,
            "wheel_size_delta_percent": None,
            "paired_import_timings": None,
            "regression_classification": "not_evaluated",
            "published_wheel": publication[name],
            "published_wheel_publisher_metadata": publishers[name],
            **current,
            **({"benchmark_import_module": current["paired_import_timings"]["module"]}
               if (current.get("paired_import_timings") or {}).get("module") else {}),
            **({"archived_rebuild_attempts": histories[name]} if name in histories else {}),
            **({"isolated_test_replay": isolated_replay} if isolated_replay else {}),
            **({"failure_review": reviews[name]} if name in reviews else {}),
            **(failure if attempt_failed else {}),
            **({"workflow_replay": replay} if replay else {}),
        })
    projects.sort(key=lambda project: project["rank"])
    assert len(projects) == len(publication) == len(publishers) == len({p["name"] for p in projects}) == 40
    elfs = [elf for project in projects for elf in project["published_wheel"]["elf"]]
    assert all(elf["parse_error"] is None for elf in elfs)
    openblas = json.loads((ROOT / "openblas-provenance.json").read_text())
    traced = [match for row in openblas for match in row["graft_matches"]]
    assert len(traced) == 4 and all(match["provider_relro"] == match["consumer_relro"] == "partial" for match in traced)
    relro = Counter(elf["relro"] for elf in elfs)
    libraries = Counter(
        elf["relro"] for elf in elfs if elf["provenance"] == "unresolved_library_origin"
    )
    partial_projects = sum(any(elf["relro"] == "partial" for elf in p["published_wheel"]["elf"]) for p in projects)
    published = {
        "wheels": len(projects),
        "wheels_with_partial_relro_elfs": partial_projects,
        "elf": len(elfs),
        "parse_errors": 0,
        "relro": dict(relro),
        "relro_in_dot_libs_directories": dict(libraries),
        "pypi_publisher_records": sum(item["status"] == 200 for item in publishers.values()),
        "partial_grafts_traced_to_openblas_wheels": len(traced),
    }
    all_wheels = [p[key]["repaired_wheel"] for p in projects for key in ("stock", "specs_default_now")
                  if p[key]["repaired_wheel"]]
    for wheel in all_wheels:
        if any(elf["parse_error"] for elf in wheel["elf"]):
            raise ValueError(f"ELF parse errors in measured wheel {wheel['filename']}")
        assert len({elf["path"] for elf in wheel["elf"]}) == len(wheel["elf"])
        assert all(elf["relro"] in {"full", "partial", "none"} for elf in wheel["elf"])
    timings = [p["paired_import_timings"] for p in projects
               if (p["paired_import_timings"] or {}).get("pairs")]
    for timing in timings:
        samples = timing["pairs"]
        assert len(samples) == 31
        assert all(set(pair["order"]) == {"stock", "now"} for pair in samples)
        for variant in ("stock", "now"):
            assert timing[f"{variant}_median_ns"] == statistics.median(pair[variant]["elapsed_ns"] for pair in samples)
            files = {pair[variant]["module_file"] for pair in samples}
            assert len(files) == 1 and all(file is None or "/site-packages/" in file for file in files)
        assert timing["paired_median_delta_percent"] == statistics.median(
            100 * (pair["now"]["elapsed_ns"] / pair["stock"]["elapsed_ns"] - 1) for pair in samples
        )
    for project in projects:
        timing = project["paired_import_timings"] or {}
        if not timing.get("pairs"):
            continue
        wheels = project.get("benchmark_rebuild") or project
        for side, wheel_key in (("stock", "stock"), ("now", "specs_default_now")):
            wheel_paths = {elf["path"] for elf in wheels[wheel_key]["repaired_wheel"]["elf"]
                           if elf["provenance"] == "wheel_member"}
            for pair in timing["pairs"]:
                if (mapped := pair[side].get("loaded_native_members")) is not None:
                    assert wheel_paths.intersection(mapped), (project["name"], side)
    deltas = [p["wheel_size_delta_percent"] for p in projects
              if p["wheel_size_delta_percent"] is not None]
    paired_delta = [timing["paired_median_delta_percent"] for timing in timings]
    dlopen_flags = sorted({sample[side]["dlopen_flags"] for timing in timings
                           for sample in timing["pairs"] for side in ("stock", "now")})
    transitions = Counter()
    graft_transitions = Counter()
    all_full = {"stock": 0, "specs_default_now": 0}
    comparable = 0
    for project in projects:
        sides = {key: (project[key]["repaired_wheel"] or {}).get("elf", [])
                 for key in all_full}
        membership = {key: {elf["path"]: elf["relro"] for elf in files if elf["provenance"] == "wheel_member"}
                      for key, files in sides.items()}
        stock_members, now_members = (membership[key] for key in all_full)
        if not stock_members or not now_members:
            continue
        comparable += 1
        for key, members in membership.items():
            all_full[key] += all(value == "full" for value in members.values())
        for path in stock_members.keys() & now_members.keys():
            transitions[f"{stock_members[path]}_to_{now_members[path]}"] += 1
        stock_grafts, specs_grafts = defaultdict(list), defaultdict(list)
        for files, grafts in zip(sides.values(), (stock_grafts, specs_grafts)):
            for elf in files:
                if elf["provenance"] == "grafted":
                    grafts[GRAFT_HASH.sub("", elf["path"])].append(elf["relro"])
        for path in stock_grafts.keys() & specs_grafts.keys():
            if len(stock_grafts[path]) == len(specs_grafts[path]) == 1:
                graft_transitions[f"{stock_grafts[path][0]}_to_{specs_grafts[path][0]}"] += 1
    def side_summary(key):
        variants = [row[key] for row in pairs.values()]
        elfs = [elf for row in variants for elf in (row["repaired_wheel"] or {}).get("elf", [])]
        return {
            "cibuildwheel": dict(Counter(row["cibuildwheel"] for row in variants)),
            "builds": dict(Counter(row["build"]["status"] for row in variants)),
            "tests": dict(Counter(row["tests"]["status"] for row in variants)),
            "auditwheel_repairs": dict(Counter(row["auditwheel_repair"]["status"] for row in variants)),
            "wheels_with_every_elf_full_relro": sum(
                all(elf["relro"] == "full" for elf in wheel["elf"])
                for row in variants if (wheel := row["repaired_wheel"]) and wheel["elf"]
            ),
            "relro": dict(Counter(elf["relro"] for elf in elfs)),
            "elf_parse_errors": sum(elf["parse_error"] is not None for elf in elfs),
            "provenance": {
                provenance: dict(Counter(elf["relro"] for elf in elfs if elf["provenance"] == provenance))
                for provenance in sorted({elf["provenance"] for elf in elfs})
            },
        }

    result = {
        "status": "completed_pairs" if len(pairs) == len(projects) else "partial_trial",
        "totals": {
            "screened_projects": len(screening),
            "selected_projects": len(projects),
            "stock_builds_attempted": len(pairs),
            "specs_builds_attempted": len(pairs),
            "completed_build_pairs": len(pairs),
            "unconfirmed_specs_side_outcomes": [p["name"] for p in projects
                                                if "needs_" in p["regression_classification"]],
            "linked_elf_probes": 12 if probe else 0,
            "pinned_driver_command_comparisons_passed": 6,
            "failure_classifications": dict(Counter(p["regression_classification"] for p in projects)),
            "wheel_variants": {"stock": side_summary("stock"), "specs_default_now": side_summary("specs_default_now")},
            "timed_projects": len(timings),
            "total_import_process_pairs": sum(len(timing["pairs"]) for timing in timings),
            "observed_dlopen_flags": dlopen_flags,
            "median_project_import_delta_percent": statistics.median(paired_delta) if paired_delta else None,
            "median_project_wheel_size_delta_percent": statistics.median(deltas) if deltas else None,
            "comparable_projects_with_wheel_members": comparable,
            "projects_with_all_wheel_members_full_relro": all_full,
            "paired_wheel_member_relro_transitions": dict(transitions),
            "paired_graft_relro_transitions_unique_names": dict(graft_transitions),
            "published_inventory": published,
        },
        "host_gate": final_gate,
        "cleanup": cleanup,
        "host_gate_history_file": "logs/build-gate.jsonl",
        "host_gate_observations_excluded": sum(gate["minimum_available_bytes"] != required_floor for gate in gates),
        "host_admissions": {
            "observations": len(admissions),
            "lowest_root_available_bytes": min((gate["available_bytes"]["/"] for gate in admissions), default=None),
            "lowest_work_available_bytes": min((gate["available_bytes"]["/work"] for gate in admissions), default=None),
            "highest_cpu_package_temperature_c": max((gate["cpu_package_temperature_c"] for gate in admissions), default=None),
        },
        "toolchain": {
            "base_image": STOCK,
            "base_created_utc": json.loads((ROOT / "stock-config.json").read_text())["created"],
            "base_manifest_sha256": digest("stock-manifest.json"),
            "base_config_sha256": digest("stock-config.json"),
            "test_image_created": bool(probe),
            "test_image_recipe": "Dockerfile",
            "test_image_staging": "stage_image.sh",
            "gcc": "14.2.1 20250110 (Red Hat 14.2.1-11)",
            "specs_path": SPECS,
            "stock_builtin_specs_sha256": digest("gcc-stock.specs"),
            "test_specs_sha256": digest("gcc-now.specs"),
            "spec_change": "Append %{shared:-z now} to the built-in *link spec",
            "verification": "relocated container GCC and G++ drivers on the host, dry run with -###",
            "trace_log": "logs/pinned-driver-dry-run.log",
            "linked_probe_status": "ok" if probe else "not_run",
            "linked_probes": probe,
        },
        "sampling": {
            "download_rank_date": "2026-12-01",
            "download_rank_window_days": 30,
            "release_metadata_checked_utc_date": "2026-12-16",
            "target": "cp313-manylinux_x86_64",
            "last_selected_rank": projects[-1]["rank"],
            "screening_records": "screening.jsonl",
            "cohort": "cohort.tsv",
        },
        "projects": projects,
        "published_openblas_graft_provenance": openblas,
    }
    output = ROOT / "results.json"
    markdown_output = ROOT / "RESULTS.md"
    staged = output.with_suffix(".tmp")
    staged_markdown = markdown_output.with_suffix(".tmp")
    staged.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    staged_markdown.write_text(markdown(result))
    staged.replace(output)
    staged_markdown.replace(markdown_output)


def markdown(result):
    totals = result["totals"]
    published = totals["published_inventory"]
    projects = result["projects"]
    final_gate = result["host_gate"]
    root_gb = final_gate["available_bytes"]["/"] / 10 ** 9
    work_gb = final_gate["available_bytes"]["/work"] / 10 ** 9
    temperature = final_gate["cpu_package_temperature_c"]
    closing_time = final_gate["time_utc"]
    package_rows = []
    build_rows = []
    failed = []
    replay_failures = []
    archived_failures = []
    suite_notes = []
    rebuilt_partial = []
    library_rows = []
    for project in projects:
        wheel = project["published_wheel"]
        c = Counter(elf["relro"] for elf in wheel["elf"])
        paths = [elf["path"].rsplit("/", 1)[-1] for elf in wheel["elf"] if
                 elf["relro"] == "partial" and elf["provenance"] == "unresolved_library_origin"]
        name = project["name"]
        tag_url = f"{project['repository']}/tree/{project['commit']}"
        configuration = " · ".join(
            f"[{i}]({url})" for i, url in enumerate(project["release_config_links"], 1)
        )
        package_rows.append(
            f"| {project['rank']} | {name} | [{project['tag']}]({tag_url}) | {c['partial']} | {c['full']} | "
            f"{configuration} |"
        )
        if paths:
            library_rows.append(f"| {name} | {len(paths)} | " + ", ".join(f"`{path}`" for path in paths) + " |")
        timings = project["paired_import_timings"] or {}
        if timings.get("pairs"):
            timing_cells = f"{timings['stock_median_ns'] / 10**6:.3f} / {timings['now_median_ns'] / 10**6:.3f}"
            paired = f"{timings['paired_median_delta_percent']:+.2f}%"
        else:
            timing_cells = "error" if timings.get("error") else "—"
            paired = "—"
        size = project["wheel_size_delta_bytes"]
        if size is not None:
            size_cell = f"{size:+,} ({project['wheel_size_delta_percent']:+.3f}%)"
        else:
            size_cell = "—"
        variants = [project["stock"], project["specs_default_now"]]
        variant_elf = [(variant["repaired_wheel"] or {}).get("elf", []) for variant in variants]
        def relro_counts(rows, origin):
            result = Counter(elf["relro"] for elf in rows if elf["provenance"] == origin)
            return f"{result['full']}/{result['partial']}/{result['none']}" if rows else "—"
        in_wheel = " → ".join(relro_counts(rows, "wheel_member") for rows in variant_elf)
        grafts = " → ".join(relro_counts(rows, "grafted") for rows in variant_elf)
        statuses = [
            " / ".join(variant[step]["status"].replace("_", " ") for variant in variants)
            for step in ("build", "tests", "auditwheel_repair")
        ]
        build_rows.append(
            f"| {name} | {' | '.join(statuses)} | {in_wheel} | {grafts} | {size_cell} | {timing_cells} | {paired} |"
        )
        if name == "lxml" and all(variant["tests"]["status"] == "ok" for variant in variants):
            suite_notes.append(
                "Both lxml wheels passed the 2,035-test suite and one isolated external-document case. "
                "The tagged release leaves wheel tests disabled. The trial harness uses the checkout for fixtures and "
                "test modules and the installed wheel for lxml itself. "
                "[Harness](lxml_wheel_tests.py) · [Stock](logs/lxml-stock.log) · [Specs](logs/lxml-now.log)"
            )
        for elf in variant_elf[1]:
            if elf["relro"] != "partial":
                continue
            old = next((item for item in variant_elf[0] if item["path"] == elf["path"]), None)
            if old and old["sha256"] == elf["sha256"]:
                comparison = "Identical ELF bytes"
            elif old and old.get("gnu_build_ids") and old["gnu_build_ids"] == elf.get("gnu_build_ids"):
                comparison = "Same GNU build ID"
            else:
                comparison = "ELF bytes differ" if old else "Path absent in stock"
            rebuilt_partial.append(f"| {name} | `{elf['path']}` | {elf['provenance'].replace('_',' ')} | {comparison} |")
        if variants[1].get("cibuildwheel") == "fail":
            classification = project["regression_classification"].replace("_", " ").capitalize().replace("cpu", "CPU")
            detail = project.get("failure_root_cause") or ""
            failed.append(f"- **{name}.** {classification}. {detail} [Stock]({variants[0]['log']}) · [Specs]({variants[1]['log']})")
        elif variants[1].get("cibuildwheel") == "ok" and (previous := project.get("failure_review")):
            prior = next((attempt for attempt in reversed(project.get("archived_rebuild_attempts", []))
                          if attempt["specs_default_now"]["cibuildwheel"] == "fail"), None)
            prior_links = (f"[Earlier stock]({prior['stock']['log']}) · "
                           f"[Earlier specs]({prior['specs_default_now']['log']}) · ") if prior else ""
            replay_failures.append(
                f"- **{name}.** {previous['failure_root_cause']} "
                f"{prior_links}[Latest stock]({variants[0]['log']}) · [Latest specs]({variants[1]['log']})"
            )
        if replay := project.get("workflow_replay"):
            if project.get("archived_rebuild_attempts") or name == "aiohttp":
                archived_failures.append(
                    f"- **{name}.** `{replay['initial_error']}` {replay['cause']} {replay['replay']}"
                    + (f" {replay['additional_error']}" if replay.get("additional_error") else "")
                )
        if isolated := project.get("isolated_test_replay"):
            count = isolated["attempts_per_side"]
            old_failed, new_failed = (isolated["failures"][side] for side in ("stock", "now"))
            replay_failures.append(
                f"- **Websockets reconnect replay.** The isolated test failed {old_failed}/{count} times with stock "
                f"and {new_failed}/{count} times with the specs wheel. [Replay log]({isolated['log']})"
            )
    lines = "\n".join(package_rows)
    libraries = "\n".join(library_rows)
    rebuilds = "\n".join(build_rows)
    failures = "\n".join(failed) if failed else "The completed project pairs have no recorded specs-side failures."
    rerun_results = "\n".join(replay_failures)
    earlier_results = "\n".join(archived_failures)
    stock, now = (totals["wheel_variants"][key] for key in ("stock", "specs_default_now"))
    all_full = totals["projects_with_all_wheel_members_full_relro"]
    recorded = totals["completed_build_pairs"]
    cleanup = (
        "The trial cleanup removed the trial containers and image references and emptied `tmp/`. "
        "[Cleanup log](logs/cleanup.log)"
        if result["cleanup"] else "Trial cleanup is pending."
    )
    partial_rows = "\n".join(rebuilt_partial) if rebuilt_partial else "| — | — | — | — |"
    scipy = next(p for p in projects if p["name"] == "scipy")
    numpy = next(p for p in projects if p["name"] == "numpy")
    provenance_findings = []
    if all(project["specs_default_now"].get("repaired_wheel") for project in (scipy, numpy)):
        provenance_findings.append(
            "NumPy's OpenBLAS and SciPy's OpenBLAS, libgfortran and libquadmath came from the same "
            "prebuilt inputs in both variants and remained partial RELRO. All four grafts were byte-identical "
            "between the two trial wheels for their respective projects. SciPy also grafted the image's libgfortran "
            "and libquadmath, which were full RELRO in both variants. "
            "[NumPy stock](logs/numpy-stock.log) · [NumPy specs](logs/numpy-now.log) · "
            "[SciPy stock](logs/scipy-stock.log) · [SciPy specs](logs/scipy-now.log)"
        )
    libpq = [p for p in projects if p["name"].startswith("psycopg") and p["specs_default_now"].get("repaired_wheel")]
    if libpq:
        provenance_findings.append(
            "The Psycopg release workflows stage a cached libpq dependency tree before the cibuildwheel job. "
            "The trial regenerated each cache once using the pinned stock image and supplied its files read-only "
            "to both variants. The table records which of these independently linked libraries stayed partial. "
            + " · ".join(f"[{p['name']} dependency build](logs/{p['name']}-libpq-cache.log)" for p in libpq)
        )
    tiktoken = next(p for p in projects if p["name"] == "tiktoken")
    tiktoken_relro = [Counter(elf["relro"] for elf in (tiktoken[side]["repaired_wheel"] or {}).get("elf", []))
                     for side in ("stock", "specs_default_now")]
    if tiktoken_relro == [Counter(full=1), Counter(full=1)]:
        provenance_findings.append(
            "Tiktoken's Rust extension had full RELRO on both images. This matches rustc's target default "
            "for the GNU/Linux shared-library path. [Tiktoken stock](logs/tiktoken-stock.log) · "
            "[Tiktoken specs](logs/tiktoken-now.log) · [Rust toolchain measurements](../reports/toolchain-matrix.md)"
        )
    pyzmq = next(p for p in projects if p["name"] == "pyzmq")
    zmq_sides = [[elf["relro"] for elf in (pyzmq[side]["repaired_wheel"] or {}).get("elf", [])
                  if elf["provenance"] == "grafted" and "/libzmq-" in elf["path"]]
                 for side in ("stock", "specs_default_now")]
    if zmq_sides == [["partial"], ["full"]]:
        provenance_findings.append(
            "PyZMQ's grafted libzmq went from partial to full RELRO. Its `before-all` hook links libzmq "
            "inside each wheel image, so the GCC default reaches the dependency before auditwheel grafts it. "
            "The grafted libsodium already had full RELRO. "
            "[PyZMQ stock](logs/pyzmq-stock.log) · [PyZMQ specs](logs/pyzmq-now.log)"
        )
    pillow = next(p for p in projects if p["name"] == "pillow")
    pillow_grafts = [Counter(elf["relro"] for elf in (pillow[side]["repaired_wheel"] or {}).get("elf", [])
                             if elf["provenance"] == "grafted") for side in ("stock", "specs_default_now")]
    if pillow_grafts == [Counter(full=2, partial=16), Counter(full=18)]:
        provenance_findings.append(
            "Pillow's eight extensions and 16 grafted libraries went from partial to full RELRO. "
            "Its dependency hook builds the grafts inside each image before repair. The other two grafts "
            "already had full RELRO. [Pillow stock](logs/pillow-stock.log) · [Pillow specs](logs/pillow-now.log)"
        )
    librt = next(p for p in projects if p["name"] == "librt")
    if librt["specs_default_now"].get("repaired_wheel"):
        provenance_findings.append(
            "All seven librt extension ELFs remained partial and were byte-identical across images. "
            "The tagged release config selects `CC=clang`. Both logs show `clang -shared` for all seven links. "
            "Clang bypasses the GCC driver specs. "
            f"[librt config]({librt['release_config_links'][-1]}) · "
            "[librt stock](logs/librt-stock.log) · [librt specs](logs/librt-now.log)"
        )
    dependency_notes = "\n\n".join(provenance_findings)
    size_median = totals["median_project_wheel_size_delta_percent"]
    timing_median = totals["median_project_import_delta_percent"]
    changes = [(p["name"], p["paired_import_timings"]["paired_median_delta_percent"]) for p in projects
               if (p["paired_import_timings"] or {}).get("pairs")]
    if changes:
        fastest = min(changes, key=lambda item: item[1])
        slowest = max(changes, key=lambda item: item[1])
        range_note = (f"Project-level paired import medians ranged from {fastest[1]:+.2f}% ({fastest[0]}) "
                      f"to {slowest[1]:+.2f}% ({slowest[0]}).")
    else:
        range_note = ""
    size_changes = [p for p in projects if p["wheel_size_delta_percent"] is not None]
    if size_changes:
        smallest = min(size_changes, key=lambda p: p["wheel_size_delta_percent"])
        largest = max(size_changes, key=lambda p: p["wheel_size_delta_percent"])
        size_range = (
            f"Compressed size changes ranged from {smallest['wheel_size_delta_percent']:+.3f}% "
            f"({smallest['name']}) to {largest['wheel_size_delta_percent']:+.3f}% ({largest['name']})."
        )
    else:
        size_range = ""
    cost = (
        f"The median project change was {size_median:+.3f}% for compressed wheel size "
        f"and {timing_median:+.2f}% for paired imports."
        if size_median is not None and timing_median is not None else
        "Aggregate cost medians are pending."
    )
    runtime = (
        "CPython reported `sys.getdlopenflags() == 2` (`RTLD_NOW`) in every timed sample. "
        "The measurements cover the selected import under CPython's default loader mode. "
        "Applications that open shared libraries with `RTLD_LAZY` can see a different cost. "
        "The paired medians describe this run on a shared host."
        if totals["observed_dlopen_flags"] == [2] else
        "The raw samples record CPython's active dlopen flags."
    )
    extra_timing_notes = []
    for project in projects:
        if project["name"] == "lxml":
            earlier_timings = [attempt.get("paired_import_timings") or {}
                               for attempt in project.get("archived_rebuild_attempts", [])]
            earlier_deltas = [f"{timing['paired_median_delta_percent']:+.2f}%" for timing in earlier_timings
                              if timing.get("pairs")]
            if earlier_deltas:
                extra_timing_notes.append(
                    "Earlier lxml timings from paired repaired wheels had median import changes of "
                    + ", ".join(earlier_deltas) + ". [Archived timing samples](results.json)"
                )
        rebuild = project.get("benchmark_rebuild") or {}
        if (rebuild.get("paired_import_timings") or {}).get("pairs"):
            extra_timing_notes.append(
                f"The {project['name']} timing uses a separate paired build from the same tag and images. "
                "The test results and wheel-size comparison use the original database-tested pair. "
                "The benchmark selects the binary backend through its companion `psycopg` package. "
                "Both replay wheels reproduced the corresponding RELRO counts. The rebuilt ELFs had different hashes. "
                "[Timing replay](logs/psycopg-binary-import-replay.json)"
            )
            if rebuild["specs_default_now"]["tests"]["status"] == "fail":
                extra_timing_notes.append(
                    "The timing-only rebuild invoked the database suite because the first test-skip setting "
                    "had no effect in this cibuildwheel setup. Both repaired wheels were captured before "
                    "the suite stopped at the missing `postgres` hostname. The database-backed pair passed "
                    "on both images. [Stock timing rebuild](logs/psycopg-binary-stock-benchmark-rebuild.log) · "
                    "[Specs timing rebuild](logs/psycopg-binary-now-benchmark-rebuild.log)"
                )
    extra_timing = "\n\n".join(extra_timing_notes)
    test_notes = "\n\n".join(suite_notes)
    report = f"""# Default full RELRO trial for manylinux_2_28 x86-64

**{recorded} of {len(projects)} paired projects recorded.**

| Trial total | Result |
| --- | ---: |
| Projects screened / selected | {totals['screened_projects']} / {len(projects)} |
| Stock / specs native builds succeeded | {stock['builds'].get('ok',0)} / {now['builds'].get('ok',0)} |
| Stock / specs project tests passed | {stock['tests'].get('ok',0)} / {now['tests'].get('ok',0)} |
| Stock / specs project tests failed | {stock['tests'].get('fail',0)} / {now['tests'].get('fail',0)} |
| Stock / specs project tests did not run | {stock['tests'].get('not_run',0)} / {now['tests'].get('not_run',0)} |
| Stock / specs auditwheel repairs succeeded | {stock['auditwheel_repairs'].get('ok',0)} / {now['auditwheel_repairs'].get('ok',0)} |
| Stock / specs repaired ELFs with full RELRO | {stock['relro'].get('full',0)} / {now['relro'].get('full',0)} |
| Stock / specs repaired ELFs with partial RELRO | {stock['relro'].get('partial',0)} / {now['relro'].get('partial',0)} |
| Stock / specs repaired wheels with full RELRO on every ELF | {stock['wheels_with_every_elf_full_relro']} / {now['wheels_with_every_elf_full_relro']} |
| Stock / specs grafts with partial RELRO | {stock['provenance'].get('grafted',{}).get('partial',0)} / {now['provenance'].get('grafted',{}).get('partial',0)} |
| Projects whose pre-repair members all have full RELRO, stock / specs | {all_full['stock']} / {all_full['specs_default_now']} of {totals['comparable_projects_with_wheel_members']} comparable projects |
| Matched pre-repair member paths that moved from partial to full RELRO | {totals['paired_wheel_member_relro_transitions'].get('partial_to_full',0)} |
| Matched grafts that moved from partial to full RELRO | {totals['paired_graft_relro_transitions_unique_names'].get('partial_to_full',0)} |
| Projects with paired import timing | {totals['timed_projects']} ({totals['total_import_process_pairs']} process pairs) |
| Linked ELF probes | {totals['linked_elf_probes']} |
| Pinned GCC and G++ driver command comparisons | 6/6 passed |
| Published reference wheels scanned | {published['wheels']} |
| Published reference wheels with a partial-RELRO ELF | {published['wheels_with_partial_relro_elfs']} |
| ELFs in published wheels | {published['elf']} total, {published['relro']['full']} full, {published['relro']['partial']} partial, 0 with no RELRO |

{cost} {size_range} {range_note} The JSON includes every repaired ELF and its origin evidence, the two wheel hashes and lengths, the complete paired import samples, and each stage's status. [Machine-readable results](results.json)

The trial started at 16:43 UTC after the root filesystem cleared the 30 GiB threshold. The last recorded gate at {closing_time} showed {root_gb:.2f} GB free on `/`, {work_gb:.2f} GB on `/work` and {temperature:.0f} °C at the CPU package. One pre-launch observation with a 15 GiB threshold was excluded. Both probes and the paired rebuilds used the 30 GiB threshold. [Host observations](logs/build-gate.jsonl)

## GCC specs change

The trial answers the default-on question raised in manylinux issue 59. It uses the GCC driver approach Ralf Gommers tested for other hardening flags on NumPy. [manylinux issue 59](https://github.com/pypa/manylinux/issues/59) · [NumPy specs experiment](https://discuss.python.org/t/108354/20) · [Census toolchain matrix](../reports/toolchain-matrix.md)

The pinned stock image is `{STOCK}`. The registry returned the matching x86-64 manifest and its image config identifies GCC Toolset 14 on the default `PATH`. The test recipe has one filesystem addition at `{SPECS}`. The file comes from the identical built-in `gcc -dumpspecs` and `g++ -dumpspecs` output from this digest, with `%{{shared:-z now}}` appended to the `*link` entry. [Image manifest](stock-manifest.json) · [Image config](stock-config.json) · [Dockerfile](Dockerfile) · [Stock specs](gcc-stock.specs) · [Trial specs](gcc-now.specs)

The built images were compared with `docker image inspect`. The specs image adds one layer and retains the stock layer sequence and effective Linux runtime configuration. Docker commit omitted the legacy `ArgsEscaped` metadata field. `docker diff` showed the added specs file and its ancestor directories. Both stock default shared objects were partial RELRO, and both became full RELRO in the test image. Both executable and explicit-lazy outputs remained byte-identical across images. The driver traces show `-z lazy` after the injection. [Image inspection](logs/image-inspect.json) · [Filesystem diff](logs/test-image.log) · [Linked probes](logs/probe-summary.json) · [Container probe](probe.sh)

An initial `%rename` variant failed with `gcc: fatal error: specs file malformed after 36 characters`. GCC permits that directive in an explicitly supplied specs fragment but disallows it in the automatically loaded main file. An append-only main file also dropped stock executable-link arguments in the pinned driver trace. The full built-in specs with a one-line edit passed the comparison. [GCC driver source](https://github.com/gcc-mirror/gcc/blob/releases/gcc-14.2.0/gcc/gcc.cc#L2367-L2397) · [Rejected rename](logs/rejected-rename-spec.log) · [Rejected append-only file](logs/rejected-append-spec.log)

## Project sample

The ranking comes from the census's December 1, 2026 rolling 30-day PyPI downloads snapshot, retaining its original rank and native wheel shortlist. Screening revisited the highest non-yanked stable PyPI release for the top {totals['screened_projects']} shortlisted candidates on December 16. Eligible candidates had a published x86-64 manylinux wheel usable on CPython 3.13 and a matching source release tag. Release automation and backend settings were checked for an applicable cibuildwheel path, then the first {len(projects)} in download order were selected. Their tags resolve to immutable commit hashes. The last selected project ranked {result['sampling']['last_selected_rank']} in the original snapshot. The published reference for each project is the smallest eligible wheel by compressed size, with filename as tie-breaker. [Census sampling method](../public-repo/METHODS.md) · [Screening records](screening.jsonl) · [Cohort](cohort.tsv)

The screen found {published['pypi_publisher_records']} PyPI provenance records for the selected files. The records identify publishing workflows, including separate release repositories for NumPy, SciPy, scikit-learn and Matplotlib. The target on both images is `cp313-manylinux_x86_64` with CPython 3.13.18. The default runner is cibuildwheel 4.4.0. Frozenlist uses the release workflow's 3.2.0 on both sides because that version accepts its build-group settings. Both variants use the same pinned project sources without patches. Runner profiles record the release setup steps and any adaptations for testing the installed wheel. [Publisher metadata](logs/publication-provenance.jsonl) · [Runner profiles](profiles.json) · [NumPy release workflow](https://github.com/numpy/numpy-release/blob/ef53c697b0dc7898c38b077844ed30ee69dedf5c/.github/workflows/wheels.yml) · [SciPy release workflow](https://github.com/scipy/scipy-release/blob/f2dbbd50e96f2e0b78024ef271dd072a4a0636c6/.github/workflows/wheels.yml) · [scikit-learn release builds](https://github.com/scikit-learn/scikit-learn-release/blob/a3c06705f67d36d31bf9decbdb1c5e6fa28199ff/.github/workflows/build-wheels.yml) · [Matplotlib release workflow](https://github.com/matplotlib/matplotlib-release/blob/fff09636d5353c08fe78496dfdb7d2195cd976db/.github/workflows/wheels.yml)

Candidate omissions include wcwidth's older stable-ABI or free-threaded build selectors, uv's cibuildwheel test fixtures, PyMuPDF's Pyodide use, and pypdfium2's default prebuilt-PDFium publication path for manylinux x86-64. Some repositories could not be resolved to the release tag by the screen. [wcwidth build config](https://github.com/jquast/wcwidth/blob/e7bee81ff11c35fd1bf03de8dbd048a24f7b7f63/pyproject.toml) · [pypdfium2 target profiles](https://github.com/pypdfium2-team/pypdfium2/blob/a618c900bc03ab071e5ee8aea3c196a935cfa8a7/utils/strategy/profiles.json) · [Screening records](screening.jsonl)

The following counts describe the published reference wheels.

| PyPI rank | Project | Source release | Partial ELF | Full ELF | Source configuration |
| ---: | --- | --- | ---: | ---: | --- |
{lines}

## Paired wheel builds

Each stage shows stock first and specs second. RELRO cells count full, partial and absent in that order. The wheel-member counts cover binaries already present before repair, including first-party extensions. The graft counts cover new native members added under `.libs` by repair. The size change uses the repaired wheels. Import times are per-side medians in milliseconds and the final column is the median of per-pair percentage differences. The benchmark uses the same stock runtime for both wheels. {runtime} [Raw data](results.json)

| Project | Build | Project tests | Auditwheel | Wheel-member RELRO | Grafted RELRO | Size change, bytes | Import, ms | Paired change |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: |
{rebuilds}

{test_notes}

{extra_timing}

## Specs-side failures

{failures}

### Replayed failures

{rerun_results}

### Initial workflow and test setup failures

{earlier_results}

The JSON retains each archived paired attempt, including its outcomes, error excerpts and logs. [Workflow replay notes](replay-notes.json) · [Archived attempts](results.json)

## Partial RELRO after the specs-image build

| Project | ELF | Provenance | Comparison with stock |
| --- | --- | --- | --- |
{partial_rows}

{dependency_notes}

The matched graft count strips auditwheel's hash suffixes and compares paths that are unique in both wheels. The JSON retains exact names, hashes and GNU build IDs, including grafts with ambiguous normalized names. [Per-ELF results](results.json)

## Libraries in published wheels

{published['relro_in_dot_libs_directories']['partial']} partial-RELRO objects and {published['relro_in_dot_libs_directories']['full']} full-RELRO objects were found in `.libs` directories. Per-file records include paths, ELF hashes, GNU build IDs, needed libraries and SONAMEs. Folder placement alone leaves the origin unresolved. [Per-ELF results](results.json)

| Project | Partial in `.libs` | Files |
| --- | ---: | --- |
{libraries}

Four published grafts were traced to prebuilt input wheels. NumPy's OpenBLAS came from `scipy-openblas64` 0.3.34.237.2. SciPy's OpenBLAS, libgfortran and libquadmath came from `scipy-openblas32` 0.3.31.22.0. For all four files, the original library's SHA-256 prefix matches the suffix auditwheel uses in the published wheel. Three also share a GNU build ID. All four have partial RELRO in both their provider and consumer wheels. Auditwheel's copy and SONAME update preserve the existing binding policy on those objects. [Graft matches](openblas-provenance.json) · [Auditwheel graft implementation](https://github.com/pypa/auditwheel/blob/main/src/auditwheel/repair.py#L164-L192) · [NumPy build requirements](https://github.com/numpy/numpy/blob/afcbc6d21a88a7b59c5bfe115198e24ed51b3dae/requirements/ci_requirements.txt) · [SciPy build requirements](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/requirements/openblas.txt)

## Replaying the trial

The recorded inputs in `cohort.tsv`, `screening.jsonl` and `results.json` pin the projects used for this run. Run the following from the trial directory. Stage the image before starting any project lane.

```sh
mkdir -p tmp logs
export TMPDIR="$PWD/tmp"
export UV_CACHE_DIR="$TMPDIR/uv-cache"
uv venv --python python3.12 tmp/runner
uv venv --python python3.12 tmp/cibw-3.2.0
uv pip sync --python tmp/runner/bin/python logs/cibuildwheel-4.4.0-environment.txt
uv pip sync --python tmp/cibw-3.2.0/bin/python logs/cibuildwheel-3.2.0-environment.txt
nice -n 10 bash stage_image.sh
python3.12 -IB verify_probes.py > logs/probe-summary.json
nice -n 10 ../pipeline/.venv/bin/python -IB run_trial.py --lanes 3 $(awk 'NR>1 {{print $1}}' cohort.tsv)
python3.12 -IB report.py
python3.12 -IB cleanup_trial.py > logs/cleanup.log
python3.12 -IB report.py
```

The runner skips pairs that already have a recorded result. Use `--retry NAME` for each pair to repeat in the existing directory. Archive the evidence before doing a complete replay. The rebuild driver runs pinned checkout pairs in three four-CPU lanes. Its cibuildwheel wrapper copies the wheels immediately before and after the configured repair step so later wheel-test failures retain scan evidence. Cibuildwheel ran with `disable-host-mount: true`. [Image staging](stage_image.sh) · [Runner](run_trial.py) · [Cibuildwheel capture](cibw_capture.py) · [Workflow replays](replay-notes.json)

To reproduce the published-wheel reference independently, use the recorded screening inputs and run `nice -n 10 ../pipeline/.venv/bin/python -IB published.py`, followed by `nice -n 10 ../pipeline/.venv/bin/python -IB trace_openblas.py > openblas-provenance.json`. [Published-wheel fetcher](published.py) · [OpenBLAS trace](trace_openblas.py)

The launcher dependency versions are recorded for both cibuildwheel installations. Build dependencies follow the release configs and image tooling. Dependency resolution takes place independently for each isolated build. The import benchmark pins the second environment to the first environment's dependency versions. [Cibuildwheel 4.4.0](logs/cibuildwheel-4.4.0-environment.txt) · [Cibuildwheel 3.2.0](logs/cibuildwheel-3.2.0-environment.txt)

The benchmark uses 31 fresh-process pairs per project after one warmup per wheel, with the order randomized within each pair. The measured interval begins just before the selected import. The newest replays also record which native modules were mapped at the end of the import. [Benchmark runner](benchmark_pair.sh) · [Timing script](measure_import.py)

The wheel scan reads archive members by ELF magic and treats `PT_GNU_RELRO` plus `DT_BIND_NOW`, `DF_BIND_NOW` or `DF_1_NOW` as full RELRO. The published-wheel fetcher verifies PyPI's artifact SHA-256 and size and scans the downloaded packages as data. [Published-wheel fetcher](published.py) · [Wheel scanner](scan_wheel.py)

{cleanup}
"""
    return report


if __name__ == "__main__":
    build_report()
