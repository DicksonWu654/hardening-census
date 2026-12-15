import argparse
import fcntl
import hashlib
import itertools
import json
import re
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from packaging.version import Version


ROOT = Path(__file__).resolve().parent.parent
PREBUILDS = {
    "platform_package", "prebuildify", "prebuild-install", "node-pre-gyp",
    "@mapbox/node-pre-gyp", "other_install_release",
}
OTHER = "other_bundled_elf"
LINK_FLAGS = ("bind_now", "nx", "cet_ibt", "cet_shstk")
OTHER_LANGUAGES = ("rust", "go", "zig")
FORTIFY = ("fortified", "partial", "unfortified", "not_applicable")
RELRO = ("full", "partial", "none")
SHARED_LIBRARY = re.compile(r"\.so(?:\.|$)", re.IGNORECASE)
ALTERNATE_OS = re.compile(r"(?:^|[/._-])(?:android|freebsd|openbsd|netbsd|sunos|solaris|darwin)(?=$|[/._-])")
GLIBC_LABEL = re.compile(r"(?:^|[/._-])(?:glibc|gnu)(?=$|[/._-])")
PREBUILD_PATH = re.compile(r"(?:^|/)prebuilds/linux[-_]x64(?=$|[/._-])")
NPM_FIRST_PARTY_LIBRARIES = {
    "@embedpdf/engine-runtime-linux-x64": {"libembedpdf.so"},
    "@ff-labs/fff-bin-linux-x64-gnu": {"libfff_c.so"},
    "@opentui/core-linux-x64": {"libopentui.so"},
    "@pact-foundation/pact-core-linux-x64-glibc": {"libpact_ffi.so"},
    "@trycua/cua-driver-linux-x64-gnu": {"libcua_driver_sdk.so"},
    "sherpa-onnx-linux-x64": {"libsherpa-onnx-c-api.so"},
    "sqlite-vec-linux-x64": {"vec0.so"},
}
ROOT_CAUSES = ("toolchain_default", "project_override", "vendored_build", "other")
CHANGE_TOOLS = {
    "A": ("manylinux_image", "meson_python", "scikit_build_core_cmake", "cmake_custom"),
    "B": ("node_gyp", "prebuildify_cross", "node_pre_gyp"),
    "C": ("maturin_cc", "setuptools_rust"),
}
CHANGE_STEPS = ("A", "A+B", "A+B+C")
ATTRIBUTION_COHORTS = {
    "pypi_top": "PyPI top 200",
    "pypi_tail": "PyPI random tail",
    "npm": "npm",
}
MANYLINUX_SIGNATURES = {"Red Hat devtoolset signature", "Red Hat gcc-toolset signature"}
CLASSIFIER_GENERATORS = {
    "bdist_wheel", "hatchling", "meson", "meson-python", "scikit-build-core", "setuptools", "skbuild",
}


@dataclass
class Artifact:
    row: dict
    ecosystem: str

    @property
    def name(self):
        return self.row["name" if self.ecosystem == "pypi" else "parent_package"]

    @property
    def package(self):
        return self.row["name" if self.ecosystem == "pypi" else "artifact_package"]

    @property
    def filename(self):
        return self.row["wheel_filename" if self.ecosystem == "pypi" else "artifact_filename"]

    @property
    def version(self):
        return self.row["version"]

    @property
    def project_version(self):
        return self.row["version" if self.ecosystem == "pypi" else "parent_version"]

    @property
    def mechanism(self):
        return self.row.get("mechanism")

    @property
    def downloads(self):
        return self.row["downloads" if self.ecosystem == "pypi" else "weekly_downloads"]

    @property
    def key(self):
        return self.ecosystem, self.package, self.version, self.filename

    @property
    def completion_key(self):
        if self.ecosystem == "pypi":
            return self.name
        return f"{self.package}@{self.version} {self.row['download_url']}"

    def metadata(self, wheel):
        return {
            "name": self.package, "version": self.version, "filename": self.filename,
            "url": self.row.get("url") or self.row.get("download_url"),
            "sha256": self.row.get("sha256"), "mechanism": self.mechanism,
            "repository_url": self.row.get("repository_url"),
            "wheel_generator": wheel.get("generator"),
        }


def read_jsonl(path, required=True):
    if not required and not path.is_file():
        return []
    with path.open(encoding="utf-8") as stream:
        fcntl.flock(stream, fcntl.LOCK_SH)
        return [json.loads(line) for line in stream if line.strip()]


def write_output(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as stream:
        temp_path = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            temp_path.chmod(0o644)
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)


def write_jsonl(path, rows):
    write_output(path, "".join(json.dumps(row, sort_keys=True, ensure_ascii=True) + "\n" for row in rows))


def identity(row):
    return tuple(row[field] for field in ("ecosystem", "package", "version", "artifact"))


def binary_index(rows):
    by_path = {}
    duplicates = Counter()
    changed = set()
    for row in rows:
        key = (*identity(row), row["path"])
        if key in by_path:
            duplicates[key] += 1
            if row != by_path[key]:
                changed.add(key)
        by_path[key] = row
    return by_path, duplicates, changed


def load_manifests(data):
    result = {}
    for ecosystem in ("pypi", "npm"):
        for row in read_jsonl(data / "manifests" / f"{ecosystem}.jsonl"):
            artifact = Artifact(row, ecosystem)
            if artifact.key in result:
                raise ValueError(f"Duplicate manifest identity {artifact.key}")
            result[artifact.key] = artifact
    return result


def compiler(comment):
    lower = comment.lower()
    producer = re.split(r"clang version|rustc version|gcc:\s*(?:\([^)]*\)\s*)?", lower, maxsplit=1)[-1]
    version = re.search(r"\d+(?:\.\d+)+(?:[-+][a-z0-9.]+)?", producer)
    version = version[0] if version else None
    if "clang version" in lower:
        return "Clang", version
    if "rustc" in lower:
        return "rustc", version
    if re.search(r"\bzig\b", lower):
        return "Zig", version
    if "intel" in lower and "compiler" in lower:
        return "Intel", version
    if not re.search(r"\b(?:gcc|gnu c|gfortran)\b", lower):
        return None
    if "ubuntu" in lower:
        return "Ubuntu GCC", version
    if "debian" in lower:
        return "Debian GCC", version
    if "alpine" in lower:
        return "Alpine GCC", version
    if "crosstool-ng" in lower:
        return "crosstool-NG GCC", version
    major = int(version.split(".")[0]) if version else 0
    if "devtoolset" in lower or ("red hat" in lower and major in {5, 6, 7, 9, 10}):
        return "Red Hat devtoolset signature", version
    if "gcc-toolset" in lower or ("red hat" in lower and major >= 12):
        return "Red Hat gcc-toolset signature", version
    if any(label in lower for label in ("red hat", "almalinux", "centos")):
        return "Other Red Hat GCC", version
    return "Other GCC", version


def compiler_group(row):
    families = {item[0] for item in row["producers"]}
    if families and families <= {"Debian GCC", "Ubuntu GCC"}:
        return "Ubuntu/Debian GCC"
    if families and all(family.startswith(("Red Hat", "Other Red Hat")) for family in families):
        return " + ".join(sorted(families))
    if len(families) > 1:
        return "Multiple compiler families"
    return next(iter(families), "No recognized compiler")


def languages(row):
    if row["language"] == "mixed":
        return sorted({item["language"] for item in row["language_evidence"]})
    return [row["language"]]


def binary_libc(binary, target=""):
    dependencies = binary.get("needed") or []
    path = binary["path"].lower()
    if ALTERNATE_OS.search(path) or ALTERNATE_OS.search(target):
        return "other_os"
    if "libc.so.7" in dependencies:
        return "other_os"
    if any(item.startswith(("libc.musl", "ld-musl")) for item in dependencies):
        return "musl"
    if any(item == "libc.so.6" or item.startswith("ld-linux") for item in dependencies):
        return "glibc"
    if "musl" in path or "musl" in target:
        return "musl"
    if GLIBC_LABEL.search(path) or GLIBC_LABEL.search(target):
        return "glibc"
    return "unknown_libc"


def ownership(binary, artifact, hits):
    path = PurePosixPath(binary["path"])
    if artifact.ecosystem == "pypi":
        return ("bundled", "auditwheel_directory") if any(
            part.endswith(".libs") for part in path.parts[:-1]
        ) else ("first_party", "wheel_member")
    if artifact.mechanism == OTHER:
        return "bundled", "other_tarball"
    if "node_modules" in path.parts or path.parts[:2] == ("package", "artifacts"):
        return "bundled", "nested_dependency"
    if path.name.endswith((".node", ".bare")):
        return "first_party", "native_addon"
    if SHARED_LIBRARY.search(path.name) or SHARED_LIBRARY.search(binary.get("soname") or ""):
        if path.name in NPM_FIRST_PARTY_LIBRARIES.get(artifact.package, set()):
            return "first_party", "project_library"
        return "bundled", "identified_library" if hits else "companion_library"
    if artifact.package.startswith(("@embedded-postgres/", "@ffmpeg-installer/", "@ffprobe-installer/")):
        return "bundled", "third_party_distribution"
    if (artifact.package == "@remotion/compositor-linux-x64-gnu" and path.name in {"ffmpeg", "ffprobe"}
            or artifact.package == "@openai/codex" and path.name in {"rg", "bwrap"}):
        return "bundled", "third_party_tool"
    return "first_party", "project_payload"


def classify(binary, artifact, hits):
    if binary["parse_error"] or binary["format"] != "elf":
        return binary
    tags = languages(binary)
    producers = sorted({value for comment in binary["compiler_comments"] if (value := compiler(comment))},
                       key=lambda item: (item[0], item[1] or ""))
    owner, source = ownership(binary, artifact, hits)
    if binary["elf_type"] not in {"DYN", "EXEC"}:
        scope = "non_loadable"
    elif binary["machine"] != "EM_X86_64":
        scope = binary["machine"] or "unknown_machine"
    elif artifact.ecosystem == "pypi":
        tag = artifact.row["platform_tag"]
        libc = binary_libc(binary)
        if libc in {"musl", "other_os"}:
            scope = libc
        else:
            scope = "headline" if tag.startswith("manylinux") and tag.endswith("_x86_64") else "other_wheel"
    else:
        scope = binary_libc(binary, f"{artifact.package}/{artifact.filename}".lower())
        if scope == "glibc":
            if artifact.mechanism in PREBUILDS:
                scope = "headline"
                if artifact.mechanism == "prebuildify" and not PREBUILD_PATH.search(binary["path"]):
                    scope = "outside_prebuild_paths"
            else:
                scope = OTHER
    return binary | {
        "scope": scope, "owner": owner, "ownership_evidence": source, "languages": tags,
        "is_c_cpp": "c_cpp" in tags and not set(OTHER_LANGUAGES).intersection(tags),
        "producers": producers, "bundled_library_hits": hits,
    }


def worst(rows, field, ordered, default=None):
    observed = {row[field] for row in rows}
    return next((item for item in reversed(ordered) if item in observed), default)


def rollup(binaries):
    cpp = [row for row in binaries if row["is_c_cpp"]]
    eligible = [row for row in cpp if row["fortify_status"] in FORTIFY[:-1]]
    pairs = Counter(item for row in binaries for item in row["producers"])
    x86 = [row for row in binaries if row["machine"] in {"EM_X86_64", "EM_386"}]
    feature_totals = {field: len(x86 if field.startswith("cet_") else binaries) for field in LINK_FLAGS}
    feature_counts = {field: sum(row[field] for row in (x86 if field.startswith("cet_") else binaries))
                      for field in LINK_FLAGS}
    return {
        "binary_count": len(binaries), "c_cpp_binary_count": len(cpp),
        "any_c_cpp_binary": bool(cpp), "fortify_eligible_binary_count": len(eligible),
        "canary_all": all(row["canary"] for row in cpp) if cpp else None,
        "canary_any": any(row["canary"] for row in cpp) if cpp else None,
        "canary_binary_count": sum(row["canary"] for row in cpp),
        "fortify_status": worst(eligible, "fortify_status", FORTIFY[:-1], "not_applicable") if cpp else None,
        "fortify_binary_counts": dict(Counter(row["fortify_status"] for row in cpp)),
        "relro_status": worst(binaries, "relro", RELRO),
        "relro_full_all": all(row["relro"] == "full" for row in binaries) if binaries else None,
        "relro_binary_counts": dict(Counter(row["relro"] for row in binaries)),
        **{f"{field}_all": count == feature_totals[field] if feature_totals[field] else None
           for field, count in feature_counts.items()},
        "protection_binary_counts": feature_counts,
        "protection_binary_denominators": feature_totals,
        "languages": sorted({language for row in binaries for language in row["languages"]}),
        "compiler_comments": sorted({c for row in binaries for c in row["compiler_comments"]}),
        "compiler_distribution": [
            {"family": family, "version": version, "binary_count": count}
            for (family, version), count in sorted(pairs.items(), key=lambda item: (item[0][0], item[0][1] or ""))
        ],
        "compiler_comment_counts": dict(Counter(c for row in binaries for c in set(row["compiler_comments"]))),
    }


def gap_reasons(binary):
    reasons = []
    if binary["is_c_cpp"]:
        if not binary["canary"]:
            reasons.append("canary")
        if binary["fortify_status"] in {"partial", "unfortified"}:
            reasons.append("fortify")
        if binary["relro"] != "full":
            reasons.append("full_relro")
    return reasons


def generator_family(value):
    words = (value or "").lower().split()
    return words[0] if words else "Unknown"


def package_record(artifacts, views, wheels):
    def primary_key(artifact):
        return (
            not any(binary["owner"] == "first_party" and identity(binary) == artifact.key
                    for binary in views["headline"]),
            artifact.mechanism == OTHER, artifact.filename,
        )

    artifacts = sorted(artifacts, key=primary_key)
    primary = artifacts[0]
    row = primary.row
    metadata = [artifact.metadata(wheels.get(artifact.key, {})) for artifact in artifacts]
    group_views = {
        scope: {owner: rollup([binary for binary in binaries if binary["owner"] == owner])
                for owner in ("first_party", "bundled")}
        for scope, binaries in sorted(views.items()) if binaries
    }
    headline = group_views.get("headline") or {owner: rollup([]) for owner in ("first_party", "bundled")}
    headline_artifacts = {identity(binary) for binary in views["headline"]}
    mechanisms = sorted({artifact.mechanism for artifact in artifacts
                         if artifact.key in headline_artifacts and artifact.mechanism})
    generator = metadata[0]["wheel_generator"]
    return {
        "ecosystem": primary.ecosystem, "rank": row["rank"], "name": primary.name,
        "version": primary.project_version, "artifact": primary.filename, "artifacts": metadata,
        "downloads": primary.downloads, "project_urls": row.get("project_urls") or {},
        "repository_url": row.get("repository_url"), "wheel_generator": generator,
        "wheel_generator_family": generator_family(generator) if primary.ecosystem == "pypi" else None,
        "npm_mechanism": primary.mechanism, "npm_headline_mechanisms": mechanisms,
        "prerelease": primary.ecosystem == "pypi" and Version(primary.version).is_prerelease,
        "headline": bool(views["headline"]), **headline["first_party"],
        "bundled": headline["bundled"], "elf_populations": group_views,
    }


def gather(data):
    manifests = load_manifests(data)
    results = data / "results"
    indexed, duplicates, changed = binary_index(read_jsonl(results / "elf.jsonl"))
    wheels = {identity(row): row for row in read_jsonl(results / "wheel_meta.jsonl")}
    libs = defaultdict(set)
    for row in read_jsonl(results / "bundled_libs.jsonl"):
        libs[(*identity(row), row["path"], row["sha256"])].add(row["lib"])

    by_artifact = defaultdict(list)
    by_package = defaultdict(list)
    views = defaultdict(lambda: defaultdict(list))
    for key, binary in indexed.items():
        artifact = manifests.get(key[:-1])
        if artifact is None:
            continue
        hits = sorted(libs.get((*key, binary["sha256"]), set()))
        binary = classify(binary, artifact, hits)
        by_artifact[artifact.key].append(binary)
        if "scope" in binary:
            views[artifact.ecosystem, artifact.name][binary["scope"]].append(binary)

    reconciliation = {}
    for ecosystem in ("pypi", "npm"):
        done_path = results / f"done_{ecosystem}.txt"
        done = set(done_path.read_text().splitlines()) if done_path.exists() else set()
        error_rows = read_jsonl(results / f"fetch_errors_{ecosystem}.jsonl", required=False)
        errors = {row["id"] if ecosystem == "npm" else row["package"]: row for row in error_rows}
        summary = Counter()
        unresolved = []
        for artifact in manifests.values():
            if artifact.ecosystem != ecosystem:
                continue
            summary["manifest"] += 1
            has_binary = artifact.key in by_artifact
            completed = artifact.completion_key in done or artifact.key in wheels or has_binary
            if completed:
                by_package[ecosystem, artifact.name].append(artifact)
                summary["scanned"] += 1
                summary["scanned_with_records"] += has_binary
                summary["stale_errors"] += artifact.completion_key in errors
                if done_path.exists():
                    summary["scanned_without_marker"] += artifact.completion_key not in done
            elif artifact.completion_key in errors:
                summary["errors"] += 1
                unresolved.append(errors[artifact.completion_key])
            else:
                summary["unaccounted"] += 1
        summary["orphan_records"] = sum(key[0] == ecosystem and key[:-1] not in manifests for key in indexed)
        summary["orphan_completion_markers"] = len(done - {
            artifact.completion_key for artifact in manifests.values() if artifact.ecosystem == ecosystem
        })
        reconciliation[ecosystem] = summary, unresolved
    packages = [package_record(artifacts, views[key], wheels) for key, artifacts in by_package.items()]
    packages.sort(key=lambda row: (row["ecosystem"], row["rank"], row["name"]))
    return packages, manifests, by_artifact, views, reconciliation, duplicates, changed


def attribution_input(packages, views):
    for package in sorted(packages, key=lambda row: (-row["downloads"], row["ecosystem"], row["rank"], row["name"])):
        key = package["ecosystem"], package["name"]
        gaps = [
            {"artifact": binary["artifact"], "path": binary["path"], "gaps": reasons,
             "compiler_comments": binary["compiler_comments"]}
            for binary in views[key]["headline"] if binary["owner"] == "first_party"
            and (reasons := gap_reasons(binary))
        ]
        if gaps:
            yield {**package, "gaps": sorted({gap for binary in gaps for gap in binary["gaps"]}),
                   "affected_binaries": sorted(gaps, key=lambda binary: (binary["artifact"], binary["path"]))}


def project_key(row):
    return row["ecosystem"], row["name"]


def first_label_value(label, keys):
    return next((label[key] for key in keys if label.get(key) is not None), None)


def merge_attribution(results, packages, affected):
    paths = sorted((results / "attribution").glob("s*.jsonl"))
    if not paths:
        return []
    package_index = {project_key(row): row for row in packages}
    affected_index = {project_key(row): row for row in affected}
    top_pypi = set(itertools.islice((project_key(row) for row in affected if row["ecosystem"] == "pypi"), 200))
    merged = {}
    for path in paths:
        for label in read_jsonl(path):
            key = project_key(label)
            if key in merged:
                raise ValueError(f"Duplicate attribution label for {key} in {path.name}")
            if key not in affected_index:
                raise ValueError(f"Attribution label has no matching gap package for {key} in {path.name}")
            package = package_index[key]
            if (label["version"] != package["version"]
                    or label["artifact"] not in {item["filename"] for item in package["artifacts"]}):
                raise ValueError(f"Attribution version or artifact mismatch for {key} in {path.name}")
            root_cause = label["root_cause"]
            fixable = label["fixable_by_toolchain"]
            tool = label["tool"]
            if (root_cause not in ROOT_CAUSES or fixable not in {"yes", "no", "unclear"}
                    or (tool is not None and (not isinstance(tool, str) or not tool.strip()))):
                raise ValueError(f"Invalid attribution classification for {key} in {path.name}")
            cohort = "npm" if key[0] == "npm" else "pypi_tail" if path.stem == "s11" else "pypi_top"
            if key[0] == "pypi" and (key in top_pypi) != (cohort == "pypi_top"):
                raise ValueError(f"Attribution cohort mismatch for {key} in {path.name}")
            scan = affected_index[key]
            merged[key] = {
                **label, **package, "gaps": scan["gaps"], "affected_binaries": scan["affected_binaries"],
                "source_shard": path.stem, "cohort": cohort, "label": label,
                "ci_image": first_label_value(label, ("ci_image", "image", "build_image")),
                "uses_cibuildwheel": first_label_value(label, ("cibuildwheel_used_for_artifact", "uses_cibuildwheel",
                                                              "cibuildwheel", "project_uses_cibuildwheel")),
            }
    return [merged[project_key(row)] for row in affected if project_key(row) in merged]


def tool_change(row):
    if row["fixable_by_toolchain"] != "yes":
        return None
    tool = row["tool"]
    if tool == "cmake_custom" and not (
        row["uses_cibuildwheel"] is True and "manylinux" in (row["ci_image"] or "").lower()
    ):
        return None
    return next((change for change, tools in CHANGE_TOOLS.items() if tool in tools), None)


def weighted_counts(rows, matches):
    selected = [row for row in rows if matches(row)]
    return len(selected), len(rows), sum(row["downloads"] for row in selected), sum(row["downloads"] for row in rows)


def change_coverage(rows):
    return [(step, weighted_counts(rows, lambda row: tool_change(row) in step.split("+"))) for step in CHANGE_STEPS]


def predict_manylinux_fix(row):
    if row["ecosystem"] != "pypi" or row["npm_mechanism"] is not None or not row["any_c_cpp_binary"]:
        return False
    if row["wheel_generator_family"] not in CLASSIFIER_GENERATORS:
        return False
    families = {producer[0] for binary in row["affected_binaries"]
                for comment in binary["compiler_comments"] if (producer := compiler(comment))}
    return bool(families & MANYLINUX_SIGNATURES) and families <= MANYLINUX_SIGNATURES | {"Other Red Hat GCC"}


def rate(count, total):
    if not total:
        return "0/0 (—)"
    if count and 100 * count / total < 0.01:
        return f"{count:,}/{total:,} (<0.01%)"
    if count < total and 100 * (total - count) / total < 0.01:
        return f"{count:,}/{total:,} (>99.99%)"
    return f"{count:,}/{total:,} ({100 * count / total:.2f}%)"


def markdown_cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ").replace("\r", " ")


def table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(map(markdown_cell, row)) + " |" for row in rows)
    return "\n".join(lines) + "\n\n"


def attribution_breakdown(rows, field, values):
    return table((field, "Packages", "Downloads"), (
        (f"`{value}`" if value is not None else "No tool label", rate(count, total), rate(downloads, all_downloads))
        for value in values
        for count, total, downloads, all_downloads in [weighted_counts(rows, lambda row: row[field] == value)]
    ))


def classifier_metrics(rows):
    counts = Counter((tool_change(row) == "A", predict_manylinux_fix(row)) for row in rows)
    tp = counts[True, True]
    fp = counts[False, True]
    fn = counts[True, False]
    tn = counts[False, False]
    return len(rows), tp, fp, fn, tn, rate(tp, tp + fp), rate(tp, tp + fn)


def attribution_report(labels, affected):
    if not affected:
        return ""
    cohorts = {cohort: [row for row in labels if row["cohort"] == cohort] for cohort in ATTRIBUTION_COHORTS}
    by_ecosystem = {ecosystem: [row for row in labels if row["ecosystem"] == ecosystem]
                    for ecosystem in ("pypi", "npm")}
    candidates = Counter(row["ecosystem"] for row in affected)
    top, tail = cohorts["pypi_top"], cohorts["pypi_tail"]
    npm_labeled, npm_candidates = len(cohorts["npm"]), candidates["npm"]
    text = "## Root causes\n\n"
    if (len(top), len(tail), npm_labeled) != (min(200, candidates["pypi"]), 25, npm_candidates):
        text += f"**Unlabeled attribution candidates** · {len(affected) - len(labels):,} of {len(affected):,}.\n\n"
        text += table(("Ecosystem", "Candidates", "Labeled", "Unlabeled"), (
            (display, candidates[key], len(by_ecosystem[key]), candidates[key] - len(by_ecosystem[key]))
            for key, display in (("pypi", "PyPI"), ("npm", "npm"))
        ))
    if not labels:
        return text

    npm_description = (f"is the full set of {npm_candidates} npm gap packages" if npm_labeled == npm_candidates
                       else f"includes {npm_labeled} of {npm_candidates} npm gap packages")
    text += f"""\
One agent label per affected package, joined to the scan by ecosystem and project, with the
version and artifact verified. The PyPI top 200 are the most-downloaded PyPI gap packages.
Shard `s11` is the random sample of 25 from the remaining PyPI gap packages. The npm cohort
{npm_description}. Package and download shares use the entire labeled
cohort shown, including missing tool labels. Tool counts and change mappings use the primary
`tool` field in the submitted label. The combined PyPI row set describes both labeled strata
together. Its selection weights differ from those of the full PyPI gap population.

"""
    for title, rows in (("PyPI · all labeled", by_ecosystem["pypi"]), *(
        (name, cohorts[key]) for key, name in ATTRIBUTION_COHORTS.items()
    )):
        text += f"### {title}\n\n"
        text += attribution_breakdown(rows, "root_cause", ROOT_CAUSES)
        tools = Counter(row["tool"] for row in rows)
        text += attribution_breakdown(rows, "tool", sorted(tools, key=lambda tool: (-tools[tool], tool or "")))

    for field, value, label in (
        ("root_cause", "toolchain_default", "Toolchain defaults"),
        ("root_cause", "project_override", "Project overrides"),
        ("tool", "manylinux_image", "`manylinux_image` labels"),
    ):
        tail_n, tail_total, _, _ = weighted_counts(tail, lambda row: row[field] == value)
        top_n, top_total, _, _ = weighted_counts(top, lambda row: row[field] == value)
        text += f"{label} account for {rate(tail_n, tail_total)} in the tail versus {rate(top_n, top_total)} in the top cohort. "
    text += f"The {len(tail)}-project tail leaves substantial uncertainty about how large those differences are.\n\n"

    text += """### Share of labeled gap packages reached by toolchain changes

Each change requires `fixable_by_toolchain = yes`. These figures count packages whose labeled
build would receive the change. They estimate potential fixes before rebuilds verify closure
of the observed gaps. The stages are cumulative unions. Download totals use the registry
windows described above.

"""
    descriptions = {
        "A": "Manylinux/cibuildwheel opt-in exporting `CFLAGS`, `CXXFLAGS` and `LDFLAGS`.",
        "B": "node-gyp opt-in.",
        "C": "maturin/cc-rs `LDFLAGS` fix.",
    }
    for change, tools in CHANGE_TOOLS.items():
        mapped = ", ".join(f"`{tool}`" for tool in tools)
        extra = " `cmake_custom` also requires labeled cibuildwheel use for a manylinux image." if change == "A" else ""
        text += f"- **{change}** · {descriptions[change]} Tool values are {mapped}.{extra}\n"
    text += "\n"
    text += table(("Ecosystem or cohort", "Changes", "Gap packages reached", "Downloads reached"), (
        (title, step, rate(count, total), rate(downloads, all_downloads))
        for title, rows in (("PyPI · all labeled", by_ecosystem["pypi"]), ("npm", by_ecosystem["npm"]),
                            ("PyPI top 200", top), ("PyPI random tail", tail))
        for step, (count, total, downloads, all_downloads) in change_coverage(rows)
    ))
    if not any(row["tool"] in CHANGE_TOOLS["C"] for row in labels):
        text += f"Neither tool mapped to C appears in the {len(labels)} primary tool labels.\n\n"
    text += ("[Share of gap per build tool](charts/gap-share-by-build-tool.svg) · "
             "[Fixed by N changes](charts/fixed-by-toolchain-changes.svg)\n\n")
    text += """### Scan-only classifier for change A

The positive reference label is a manylinux-image or equivalent build with `fixable_by_toolchain = yes`,
using the change A mapping above. A prediction requires a PyPI C/C++ gap package with no npm
mechanism, a Wheel Generator in the allowlist below, and a Red Hat devtoolset or gcc-toolset
signature in at least one affected binary's compiler comments. If an affected binary contributes
another recognized family, only other Red Hat GCC is allowed. Ubuntu/Debian GCC, Clang and other
recognized producers therefore rule out a positive prediction. An unrecognized comment supplies
no compiler evidence. The rule uses scan and manifest fields.

"""
    text += "Wheel Generator allowlist · " + ", ".join(f"`{value}`" for value in sorted(CLASSIFIER_GENERATORS)) + ".\n\n"
    text += ("I compared rule variants on the top 200 before evaluating the random tail. "
             "The all-label metrics include that development cohort. npm contributes no positive labels for A. "
             "Precision divides true positives by predicted positives. Recall divides true positives by labeled positives.\n\n")
    metrics = {
        title: classifier_metrics(rows) for title, rows in (
            ("All agent labels", labels), ("PyPI · all labeled", by_ecosystem["pypi"]), ("PyPI top 200", top),
            ("PyPI random tail", tail), ("npm", by_ecosystem["npm"]),
        )
    }
    text += table(("Evaluation cohort", "Labels", "TP", "FP", "FN", "TN", "Precision", "Recall"), (
        (title, *values) for title, values in metrics.items()
    ))
    text += ("The estimates below are raw positive prediction shares over all gap packages in "
             "`attrib_input.jsonl`, including packages with agent labels. Download estimates stay within each ecosystem.\n\n")
    full = {ecosystem: [row for row in affected if row["ecosystem"] == ecosystem] for ecosystem in ("pypi", "npm")}
    merged_count, merged_total, _, _ = weighted_counts(affected, predict_manylinux_fix)
    text += table(("Population", "Predicted fixable by A", "Download-weighted prediction share"), (
        *((title, rate(count, total), rate(downloads, all_downloads))
          for ecosystem, title in (("pypi", "PyPI"), ("npm", "npm"))
          for count, total, downloads, all_downloads in [weighted_counts(full[ecosystem], predict_manylinux_fix)]),
        ("All gap packages", rate(merged_count, merged_total), "Different registry download windows"),
    ))
    text += (f"Measured precision was {metrics['All agent labels'][-2]} across all labels and "
             f"{metrics['PyPI random tail'][-2]} in the held-out random tail. The extrapolation "
             "can include false positives and miss eligible packages. It can also misclassify "
             "CFLAGS overrides and prebuilt objects that retain a manylinux compiler signature.\n\n")
    return text


def labeled(text, function, select=lambda row: True):
    return text, select, function


CPP = lambda row: row["any_c_cpp_binary"]
BINARY = lambda row: row["binary_count"] > 0
METRICS = [
    labeled("Canary missing in any C/C++ binary", lambda row: not row["canary_all"], CPP),
    labeled("Canary missing in all C/C++ binaries", lambda row: not row["canary_any"], CPP),
    *(labeled(f"FORTIFY · {status.replace('_', ' ')}", lambda row, s=status: row["fortify_status"] == s, CPP)
      for status in FORTIFY),
    *(labeled(f"RELRO · {status}", lambda row, s=status: row["relro_status"] == s, BINARY)
      for status in RELRO),
    *(labeled(label, lambda row, f=field: row[f"{f}_all"],
              lambda row, f=field: row["protection_binary_denominators"][f] > 0)
      for field, label in zip(LINK_FLAGS, ("BIND_NOW · all", "NX · all", "CET IBT · all", "CET SHSTK · all"))),
]


def estimates(group, select, measure):
    eligible = [(package, view) for package, view in group if select(view)]
    hits = [(package, view) for package, view in eligible if measure(view)]
    return len(hits), len(eligible), sum(p["downloads"] for p, _ in hits), sum(p["downloads"] for p, _ in eligible)


def package_metrics(group):
    rows = []
    for label, select, measure in METRICS:
        count, total, downloads, all_downloads = estimates(group, select, measure)
        rows.append((label, rate(count, total), rate(downloads, all_downloads)))
    return table(("Protection and filter", "Packages", "Downloads"), rows)


def compiler_breakdown(binaries):
    cpp = [row for row in binaries if row["is_c_cpp"]]
    gaps = {
        "Any listed gap": [row for row in cpp if gap_reasons(row)],
        "No canary": [row for row in cpp if not row["canary"]],
        "FORTIFY gap": [row for row in cpp if row["fortify_status"] in {"partial", "unfortified"}],
        "Full RELRO gap": [row for row in cpp if row["relro"] != "full"],
    }
    groups = sorted({compiler_group(row) for row in cpp})
    result = table(("Compiler group", "All C/C++", *gaps), (
        (group, rate(sum(compiler_group(row) == group for row in cpp), len(cpp)),
         *(rate(sum(compiler_group(row) == group for row in rows), len(rows)) for rows in gaps.values()))
        for group in groups
    ))
    signatures = {
        "Red Hat devtoolset or gcc-toolset": {"Red Hat devtoolset signature", "Red Hat gcc-toolset signature"},
        "Ubuntu or Debian GCC": {"Ubuntu GCC", "Debian GCC"},
        "Clang": {"Clang"},
    }
    result += ("These signature shares include binaries with multiple compiler families. "
               "A binary can appear in more than one row.\n\n")
    result += table(("Signature present", *gaps), (
        (label, *(rate(sum(any(producer[0] in families for producer in row["producers"]) for row in rows),
                       len(rows)) for rows in gaps.values()))
        for label, families in signatures.items()
    ))
    observed = defaultdict(list)
    for row in cpp:
        for item in set(row["compiler_comments"]):
            observed[item].append(row)
    counts = Counter({name: sum(bool(gap_reasons(row)) for row in rows) for name, rows in observed.items()})
    result += "<details>\n<summary>Exact compiler comments on affected C/C++ binaries</summary>\n\n"
    result += table(("Producer comment", "Binaries with any gap", "Within this comment"), (
        (comment, rate(count, len(gaps["Any listed gap"])), rate(count, len(observed[comment])))
        for comment, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])) if count
    ))
    return result + "</details>\n\n"


def generator_breakdown(group, ecosystem):
    groups = defaultdict(list)
    for package, view in group:
        if not view["binary_count"]:
            continue
        label = package["wheel_generator_family"] if ecosystem == "pypi" else " + ".join(
            package["npm_headline_mechanisms"]
        )
        groups[label].append((package, view))
    rows = []
    for label, members in sorted(groups.items(), key=lambda entry: (-len(entry[1]), entry[0])):
        measures = (
            (CPP, lambda row: not row["canary_all"]),
            (lambda row: row["fortify_eligible_binary_count"] > 0,
             lambda row: row["fortify_status"] in {"partial", "unfortified"}),
            (BINARY, lambda row: not row["relro_full_all"]),
        )
        values = [estimates(members, select, measure) for select, measure in measures]
        rows.append((label, rate(len(members), sum(map(len, groups.values()))),
                     *(f"{rate(a, b)} · {rate(c, d)}" for a, b, c, d in values)))
    return table(("Wheel Generator" if ecosystem == "pypi" else "npm mechanism",
                  "First-party packages", "Any C/C++ canary gap", "Applicable FORTIFY gap", "Any full RELRO gap"), rows)


def language_breakdown(binaries):
    subset = [row for row in binaries if set(OTHER_LANGUAGES).intersection(row["languages"])]
    rows = []
    for owner in ("first_party", "bundled"):
        for tag in OTHER_LANGUAGES:
            members = [row for row in subset if row["owner"] == owner and tag in row["languages"]]
            rows.append((owner.replace("_", " "), tag, rate(len(members), sum(row["owner"] == owner for row in binaries)),
                         rate(sum(row["relro"] == "full" for row in members), len(members)),
                         rate(sum(row["relro"] == "partial" for row in members), len(members)),
                         *(rate(sum(row[field] for row in members), len(members)) for field in LINK_FLAGS)))
    return table(("Headline view", "Language", "Binaries in view", "Full RELRO", "Partial RELRO",
                  "BIND_NOW", "NX", "IBT", "SHSTK"), rows)


def platform_slices(binaries):
    text = ("## Windows and macOS binary slice\n\n"
            "Denominators are successfully parsed files of each format and ecosystem. These are incidental "
            "members of the sampled artifacts. PE includes managed and nonstandard machine IDs, "
            "so aggregate PE rates describe image flags across the scanner's full PE slice. "
            "Mach-O canary requires a marker in all slices and FORTIFY shows any checked import. "
            "arm64e is measured only among arm64 slices, including those inside universal files.\n\n")
    pe_flags = {
        "/GS cookie": "gs_cookie", "CFG": "guard_cf", "DYNAMIC_BASE": "dynamic_base",
        "HIGH_ENTROPY_VA": "high_entropy_va", "NX_COMPAT": "nx_compat", "CET-compat": "cet_compat",
    }
    for fmt in ("pe", "mach_o"):
        groups = {ecosystem: [row for row in binaries if row["ecosystem"] == ecosystem and row["format"] == fmt
                              and not row["parse_error"]] for ecosystem in ("pypi", "npm")}
        if fmt == "pe":
            rows = [(label, *(rate(sum(bool(row[field]) for row in group), len(group))
                              for group in groups.values())) for label, field in pe_flags.items()]
            text += "### Windows PE\n\n"
        else:
            rows = [(label, *(rate(sum(bool(row[field]) for row in group), len(group))
                              for group in groups.values()))
                    for label, field in (("Canary", "canary"), ("FORTIFY import", "fortify_chk_imports"))]
            arms = [[s for row in group for s in row["slices"] if s["machine"] == "ARM64"]
                    for group in groups.values()]
            rows.append(("arm64e", *(rate(sum(s["arm64e"] for s in group), len(group)) for group in arms)))
            text += "### macOS Mach-O\n\n"
        text += table(("Marker", "PyPI", "npm"), rows)
    return text


def comparison(all_group, final_group):
    rows, changes = [], []
    for label, select, measure in METRICS:
        a, b, c, d = estimates(all_group, select, measure)
        x, y, z, w = estimates(final_group, select, measure)
        pkg_delta = 100 * (x / y - a / b) if b and y else None
        dl_delta = 100 * (z / w - c / d) if d and w else None
        changes.append((label, pkg_delta, dl_delta))
        rows.append((label, rate(x, y), rate(z, w),
                     f"{pkg_delta:+.2f} pp" if pkg_delta is not None else "—",
                     f"{dl_delta:+.2f} pp" if dl_delta is not None else "—"))
    return table(("Protection and filter", "Final-release packages", "Final-release downloads",
                  "Package change", "Download change"), rows), changes


def report(packages, manifests, by_artifact, views, reconciliations, duplicates, changed, audit, attribution):
    text = """# Native package hardening census

Run from `pipeline/` with the project Python 3.12 environment.

```sh
TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I aggregate.py
TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I charts.py
```

[Ecosystem coverage](charts/coverage-by-ecosystem.svg) ·
[Compiler coverage](charts/coverage-by-compiler.svg) ·
[Download rank deciles](charts/coverage-by-download-rank.svg)

## Headline populations and filters

PyPI uses the selected manylinux x86-64 wheel for each project. A binary's own path and dependencies
can identify a musl or non-Linux target. A dual manylinux/musllinux wheel tag by itself only
expresses compatibility. npm uses x86-64 glibc Linux
executables and shared objects from the recorded platform, prebuild or install-release mechanisms.
glibc evidence is a glibc dependency or an explicit GNU/glibc target label. For prebuildify,
the member must be under a Linux x64 prebuild path. The x86-64 ELF marker alone says nothing
about libc, so unresolved cases have their own row in the population inventory. Both ecosystems
use loadable ELF images (ET_DYN and ET_EXEC) for protection rates.

Packages are ranked manifest projects. npm merges all selected artifacts for a ranked parent
and applies the parent's weekly download count once per rate. Platform packages recorded only
as related names do not add download weight. PyPI uses the manifest's
download snapshot. Download rates divide the downloads of matching projects by the downloads
of eligible projects. These counts are package popularity proxies and cover all platforms in
their source rankings. PyPI and npm download counts use different collection windows.

The first-party view includes project extensions and other project payloads. The bundled view
uses PyPI files under any `*.libs/` directory and npm companion shared libraries, nested
dependencies and identified third-party distributions. The npm project-library exceptions in
`aggregate.py` preserve libraries that are the platform package's delivered project code.
The bundled-library detections corroborate filenames and library identities. Embedded library
hits in a first-party binary do not reclassify the file. Other npm tarballs have their own
population. Ownership is inferred from packaging layout and known payloads.

Canary and FORTIFY rates use packages with at least one C/C++ binary in the stated view.
Mixed binaries with Rust, Go or Zig evidence are excluded from these two measures because
runtime imports can supply the markers. The FORTIFY rollup takes the worst applicable
binary status, from unfortified through partial to fortified. A package is not applicable
when none of its C/C++ binaries has checked or candidate imports. RELRO reports the
weakest binary status in a package. BIND_NOW, NX and CET require every binary in the
view to carry the marker. These linker measures use all languages. Canary and FORTIFY
measure visible symbol and import evidence. A missing marker can also reflect inlining, stripping
or a build with no functions that needed a guard. The scanner includes a few FORTIFY candidates
without direct glibc checked wrappers. [Scanner semantics](scanner.md)

"""
    for ecosystem, display in (("pypi", "PyPI"), ("npm", "npm")):
        projects = [row for row in packages if row["ecosystem"] == ecosystem]
        headline = [row for row in projects if row["headline"]]
        text += f"### {display}\n\n"
        text += (f"Headline ELF present in **{rate(len(headline), len(projects))}** scanned projects. "
                 "Each view's linker denominator requires at least one binary in that view.\n\n")
        for owner, title in (("first_party", "First-party binaries"), ("bundled", "Bundled libraries")):
            group = [(row, row if owner == "first_party" else row["bundled"]) for row in headline]
            text += f"#### {title}\n\n"
            text += package_metrics(group)

    text += ("## PyPI final releases only\n\n"
             "PEP 440 prereleases include development, alpha, beta and release-candidate versions. "
             "This sensitivity check removes those projects without substituting another wheel.\n\n")
    pypi = [row for row in packages if row["ecosystem"] == "pypi"]
    prereleases = sum(Version(artifact.version).is_prerelease for artifact in manifests.values()
                      if artifact.ecosystem == "pypi")
    pypi_manifest = reconciliations["pypi"][0]["manifest"]
    text += f"Prerelease selections account for {rate(prereleases, pypi_manifest)} PyPI manifest wheels.\n\n"
    for owner, title in (("first_party", "First-party binaries"), ("bundled", "Bundled libraries")):
        all_group = [(row, row if owner == "first_party" else row["bundled"]) for row in pypi if row["headline"]]
        final_group = [(row, view) for row, view in all_group if not row["prerelease"]]
        result, changes = comparison(all_group, final_group)
        text += f"### {title}\n\n" + result
        for index, label in ((1, "package count"), (2, "downloads")):
            comparable = [item for item in changes if item[index] is not None]
            if comparable:
                biggest = max(comparable, key=lambda item: abs(item[index]))
                text += f"The largest change by {label} is in “{biggest[0]}” ({biggest[index]:+.2f} pp). "
        all_canary, all_cpp, _, _ = estimates(all_group, CPP, lambda row: not row["canary_all"])
        final_canary, final_cpp, _, _ = estimates(final_group, CPP, lambda row: not row["canary_all"])
        if all_cpp and final_cpp and 2 * all_canary > all_cpp and 2 * final_canary > final_cpp:
            text += "A majority of C/C++ projects have at least one missing canary marker in both samples."
        text += "\n\n"

    text += ("## Compiler signatures and packaging tools\n\n"
             "Compiler groups use first-party headline C/C++ binaries. Gap columns show shares of "
             "the affected binaries for that protection. An affected binary lacks a canary marker, "
             "has partial or unfortified FORTIFY evidence, or lacks full RELRO. Groups assign one "
             "label per binary. Exact comments can overlap because a linked image can retain "
             "several producer strings. Red Hat GCC 5–7, 9 and 10 suggest CentOS devtoolset, including "
             "manylinux2014-era builds. Red Hat GCC 12 and newer suggest gcc-toolset, as used by "
             "AlmaLinux manylinux images. Stock Red Hat GCC and ambiguous GCC 11 signatures are shown "
             "separately. A producer string and wheel compatibility tag can suggest a toolchain, "
             "and the experiments independently measure its defaults. Neither identifies the build "
             "environment uniquely. [Toolchain defaults](defaults.md)\n\n")
    for ecosystem, display in (("pypi", "PyPI"), ("npm", "npm")):
        group = [(row, row) for row in packages if row["ecosystem"] == ecosystem and row["headline"]]
        binaries = [binary for package, _ in group for binary in views[ecosystem, package["name"]]["headline"]]
        text += f"### {display}\n\n"
        text += compiler_breakdown([row for row in binaries if row["owner"] == "first_party"])
        text += ("The packaging groups use first-party packages. Each gap cell shows package count "
                 "then downloads, within its row. Wheel Generator identifies the writer recorded in "
                 "WHEEL and can differ from the build backend. npm labels describe artifact delivery.\n\n")
        text += generator_breakdown(group, ecosystem)
        text += ("Rust, Go and Zig coverage is binary-level and includes any matching scanner language "
                 "evidence. Language rows can overlap.\n\n")
        text += language_breakdown(binaries)

    text += "## Other ELF populations\n\n"
    text += ("The inventory denominator is all successfully parsed ELF records in that ecosystem, "
             "including relocatable files. Architectures appear before any libc classification, so "
             "the musl row describes x86-64 only. The npm tarball mechanism subtotal spans all ELF "
             "architectures and overlaps the inventory rows.\n\n")
    all_binaries = list(itertools.chain.from_iterable(by_artifact.values()))
    populations = Counter((row["ecosystem"], row["scope"]) for row in all_binaries if "scope" in row)
    other_artifacts = {key for key, artifact in manifests.items() if artifact.mechanism == OTHER and key in by_artifact}
    other_binaries = [row for key in other_artifacts for row in by_artifact[key] if "scope" in row]
    other_by_parent = defaultdict(list)
    for row in other_binaries:
        if row["scope"] != "non_loadable":
            other_by_parent[manifests[identity(row)].name].append(row)
    other_group = [(package, rollup(other_by_parent[package["name"]]))
                   for package in packages if package["ecosystem"] == "npm" and package["name"] in other_by_parent]
    total_elf = {ecosystem: sum(count for (name, _), count in populations.items() if name == ecosystem)
                 for ecosystem in ("pypi", "npm")}
    scope_labels = {
        "headline": "Headline", OTHER: "Other npm tarballs · x86-64 glibc",
        "unknown_libc": "x86-64 · libc unresolved", "musl": "x86-64 · musl",
        "other_os": "x86-64 · other OS", "outside_prebuild_paths": "x86-64 glibc · outside prebuild path",
        "non_loadable": "Relocatable or other non-loadable ELF",
    }
    scopes = sorted({scope for _, scope in populations}, key=lambda scope: (scope != "headline", scope))
    rows = [(scope_labels.get(scope, scope), *(rate(populations[name, scope], total_elf[name])
             for name in ("pypi", "npm"))) for scope in scopes]
    rows.append(("Other npm tarballs · all parsed ELF", "—", rate(len(other_binaries), total_elf["npm"])))
    text += table(("ELF population", "PyPI binaries", "npm binaries"), rows)
    npm_scanned = reconciliations["npm"][0]["scanned"]
    text += (f"Other bundled ELF accounts for {rate(len(other_artifacts), npm_scanned)} scanned npm artifacts. "
             "The rates below cover the hosted executables and shared objects in those artifacts. "
             "For these unfiltered ELF populations CET uses x86 only.\n\n")
    text += package_metrics(other_group)
    text += "### Protection markers outside the headline\n\n"
    text += ("Each denominator is loadable ELF files in its ecosystem and population. Canary uses "
             "C/C++ files, FORTIFY uses applicable C/C++ files, and CET uses x86 files.\n\n")
    rows = []
    for (ecosystem, scope), _ in sorted(populations.items()):
        if scope in {"headline", "non_loadable"}:
            continue
        subset = [row for row in all_binaries if row["ecosystem"] == ecosystem and row.get("scope") == scope]
        cpp = [row for row in subset if row["is_c_cpp"]]
        applicable = [row for row in cpp if row["fortify_status"] in FORTIFY[:-1]]
        x86 = [row for row in subset if row["machine"] in {"EM_X86_64", "EM_386"}]
        rows.append((ecosystem, scope_labels.get(scope, scope),
                     rate(sum(row["canary"] for row in cpp), len(cpp)),
                     rate(sum(row["fortify_status"] == "fortified" for row in applicable), len(applicable)),
                     rate(sum(row["relro"] == "full" for row in subset), len(subset)),
                     rate(sum(row["bind_now"] for row in subset), len(subset)),
                     rate(sum(row["nx"] for row in subset), len(subset)),
                     *(rate(sum(row[field] for row in x86), len(x86)) for field in LINK_FLAGS[-2:])))
    text += table(("Ecosystem", "ELF population", "Canary", "Fortified", "Full RELRO", "BIND_NOW",
                   "NX", "IBT", "SHSTK"), rows)
    text += platform_slices(all_binaries)

    text += ("## Most-downloaded packages with both gaps in the same binary\n\n"
             "A package qualifies if a first-party headline C/C++ binary has neither a canary marker "
             "nor any checked FORTIFY import and has at least one candidate FORTIFY import. "
             "Sort uses the native registry's published download count. The two registry windows "
             "differ, so the combined ordering is descriptive.\n\n")
    top = []
    eligible = Counter()
    for package in packages:
        binaries = views[package["ecosystem"], package["name"]]["headline"]
        candidates = [row for row in binaries if row["owner"] == "first_party" and row["is_c_cpp"]
                      and row["fortify_status"] in FORTIFY[:-1]]
        eligible[package["ecosystem"]] += bool(candidates)
        count = sum(not row["canary"] and row["fortify_status"] == "unfortified" for row in candidates)
        if count:
            top.append((package, count, len(candidates)))
    for ecosystem, display in (("pypi", "PyPI"), ("npm", "npm")):
        count = sum(package["ecosystem"] == ecosystem for package, _, _ in top)
        text += (f"- {display} has {rate(count, eligible[ecosystem])} qualifying projects among those "
                 "with applicable first-party C/C++ FORTIFY imports.\n")
    text += "\n"
    text += table(("Ecosystem", "Rank", "Project", "Version", "Downloads", "Affected/eligible binaries",
                   "Wheel Generator or npm mechanism"), (
        (row["ecosystem"], row["rank"], row["name"], row["version"], f"{row['downloads']:,}", rate(count, total),
         row["wheel_generator"] or row["npm_mechanism"] or "Unknown")
        for row, count, total in sorted(top, key=lambda item: (-item[0]["downloads"], item[0]["name"]))[:50]
    ))

    text += attribution
    text += ("## Validation\n\n"
             "Artifact counts use exact manifest identities. Completed artifacts come from the fetcher "
             "completion markers, corroborated by scanner rows or wheel metadata. An artifact can "
             "complete with zero native records. Fetch errors count only unresolved artifact failures. "
             "Per-file parse errors are counted separately.\n\n")
    rows = []
    for ecosystem, (values, errors) in reconciliations.items():
        manifest = values["manifest"]
        rows.append((ecosystem, manifest, rate(values["scanned"], manifest),
                     rate(values["scanned_with_records"], manifest), rate(values["errors"], manifest),
                     rate(values["unaccounted"], manifest), values["scanned_without_marker"],
                     values["orphan_records"], values["orphan_completion_markers"], values["stale_errors"]))
    text += table(("Ecosystem", "Manifest artifacts", "Completed", "With binary records", "Fetch errors",
                   "Unaccounted", "Completed without marker", "Orphan records", "Orphan markers", "Stale errors"), rows)
    for _, errors in reconciliations.values():
        for error in errors:
            text += f"Fetch error for `{error['package']}` · {error.get('error') or error.get('reason')}.\n\n"
    for ecosystem in ("pypi", "npm"):
        subset = [row for row in all_binaries if row["ecosystem"] == ecosystem]
        extras = sum(count for key, count in duplicates.items() if key[0] == ecosystem and key[:-1] in manifests)
        conflicts = sum(key[0] == ecosystem and key[:-1] in manifests for key in changed)
        text += (f"- {ecosystem} has {rate(sum(bool(row['parse_error']) for row in subset), len(subset))} parse errors "
                 f"among matched, deduplicated binary records. Duplicate rows beyond one per identity/path "
                 f"account for {rate(extras, len(subset) + extras)} rows, with {conflicts} conflicting paths. "
                 "When a path repeats, the last record wins.\n")
    if duplicates:
        text += "\n" + table(("Ecosystem", "Package", "Version", "Artifact", "Path", "Extra rows", "Changed"), (
            (*key, count, "yes" if key in changed else "no") for key, count in sorted(duplicates.items())
        ))
    return text + "\n" + audit


def main():
    parser = argparse.ArgumentParser(description="Aggregate the binary hardening census.")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--reports-dir", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    packages, manifests, artifacts, views, reconciliation, duplicates, changed = gather(args.data_dir)
    results = args.data_dir / "results"
    affected = list(attribution_input(packages, views))
    labels = merge_attribution(results, packages, affected)
    attribution = attribution_report(labels, affected)
    write_jsonl(results / "packages.jsonl", packages)
    write_jsonl(results / "attrib_input.jsonl", affected)
    if labels:
        write_jsonl(results / "attribution.jsonl", labels)
    path = args.reports_dir / "numbers.md"
    audit = "### Fresh-download readelf spot check\n\nNo spot check is recorded for this run.\n"
    with (results / "elf.jsonl").open("rb") as stream:
        scanner_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    marker = f"<!-- fresh-download audit {scanner_digest} -->"
    if path.exists():
        previous = path.read_text(encoding="utf-8").partition(marker)[2]
        if previous:
            audit = previous.lstrip("\n")
    write_output(path, report(packages, manifests, artifacts, views, reconciliation, duplicates, changed,
                              marker + "\n\n" + audit, attribution))
    for ecosystem, (counts, _) in reconciliation.items():
        projects = [row for row in packages if row["ecosystem"] == ecosystem]
        print(f"{ecosystem}: {counts['manifest']} artifacts = {counts['scanned']} scanned + "
              f"{counts['errors']} errors + {counts['unaccounted']} unaccounted; "
              f"{len(projects)} projects, {sum(row['headline'] for row in projects)} headline")
    print(f"{len(affected)} attribution rows; {sum(duplicates.values())} duplicate records")
    if labels:
        print(f"Merged {len(labels)} agent labels across {len({row['source_shard'] for row in labels})} shards")


if __name__ == "__main__":
    main()
