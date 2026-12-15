from collections import Counter
import json
import re


STATES = frozenset({"present", "absent", "unknown", "inapplicable", "parse-error"})
APPLICABLE = {"present", "absent"}


def without_duplicate_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON keys")
    return result


def load_report(path):
    with path.open(encoding="utf-8") as stream:
        report = json.load(stream, object_pairs_hook=without_duplicate_keys)
    if not isinstance(report, dict) or type(report.get("schema_version")) is not int or report["schema_version"] != 1:
        raise ValueError(f"{path}: expected scan schema version 1")
    try:
        archive = report["archive"]
        if not re.fullmatch("[0-9a-f]{64}", archive["sha256"]) or archive["format"] not in {"wheel", "npm-tarball"}:
            raise ValueError("invalid archive identity")
        members = {}
        slices = {}
        formats = {"elf", "pe", "mach_o"}
        for member in report["members"]:
            name = member["path"]
            if (not isinstance(name, str) or not name or name in members or member["format"] not in formats
                    or not re.fullmatch("[0-9a-f]{64}", member["sha256"]) or not member["slices"]):
                raise ValueError("invalid or duplicate member identity")
            members[name] = member
            for item in member["slices"]:
                arch = item["architecture"]
                if not isinstance(arch, str) or not arch:
                    raise ValueError("invalid architecture identity")
                if not item["observations"] or any(obs["state"] not in STATES for obs in item["observations"].values()):
                    raise ValueError("invalid observations")
                if arch == "unknown":
                    continue
                key = (name, member["format"], arch)
                if key in slices:
                    raise ValueError(f"duplicate architecture for {name!r}")
                slices[key] = member, item
        if any(not isinstance(report[key], dict) for key in ("scanner", "coverage")):
            raise ValueError("invalid scanner or coverage metadata")
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f"{path}: invalid scan report: {error}") from error
    return report, members, slices


def member_ref(member):
    return {key: member[key] for key in ("path", "format", "sha256")}


def totals(report):
    states = Counter(obs["state"] for member in report["members"] for item in member["slices"]
                     for obs in item["observations"].values())
    return {"inventory": report["coverage"], "observation_states": {state: states[state] for state in sorted(STATES)}}


def compare(old_path, new_path):
    old, old_members, old_slices = load_report(old_path)
    new, new_members, new_slices = load_report(new_path)
    if old["archive"]["format"] != new["archive"]["format"]:
        raise ValueError("reports must have the same archive format")
    gaps, improvements, state_changes = [], [], []
    for key in sorted(old_slices.keys() & new_slices.keys()):
        name, kind, arch = key
        old_member, before = old_slices[key]
        new_member, after = new_slices[key]
        for feature in sorted(before["observations"].keys() | after["observations"].keys()):
            left = before["observations"].get(feature, {}).get("state")
            right = after["observations"].get(feature, {}).get("state")
            if left == right:
                continue
            change = {"path": name, "format": kind, "architecture": arch, "feature": feature,
                      "old_sha256": old_member["sha256"], "new_sha256": new_member["sha256"],
                      "old_state": left, "new_state": right}
            if left in APPLICABLE and right in APPLICABLE:
                (gaps if right == "absent" else improvements).append(change)
            else:
                state_changes.append(change)
    return {
        "comparison_version": 1,
        "old_archive": old["archive"], "new_archive": new["archive"],
        "scanner_changed": old["scanner"] != new["scanner"],
        "new_gaps": gaps, "improvements": improvements,
        "added_members": [member_ref(new_members[key]) for key in sorted(new_members.keys() - old_members.keys())],
        "removed_members": [member_ref(old_members[key]) for key in sorted(old_members.keys() - new_members.keys())],
        "added_slices": [dict(member_ref(new_slices[key][0]), architecture=key[2])
                         for key in sorted(new_slices.keys() - old_slices.keys())],
        "removed_slices": [dict(member_ref(old_slices[key][0]), architecture=key[2])
                           for key in sorted(old_slices.keys() - new_slices.keys())],
        "coverage": {"old": totals(old), "new": totals(new), "state_changes": state_changes},
    }
