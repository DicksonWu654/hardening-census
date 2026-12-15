import argparse
import os
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import aggregate


ECOSYSTEMS = {"pypi": "PyPI", "npm": "npm"}
COLORS = ("#1768AC", "#008170", "#A85113", "#7B4B99", "#335269", "#B34161", "#537515")
COVERAGE = (
    ("Canary", "canary_all", aggregate.CPP, lambda row: row["canary"]),
    ("FORTIFY", "fortify_status", lambda row: row["fortify_eligible_binary_count"] > 0,
     lambda row: row["fortify_status"] == "fortified"),
    ("Full RELRO", "relro_full_all", aggregate.BINARY, lambda row: row["relro"] == "full"),
    ("BIND_NOW", "bind_now_all", aggregate.BINARY, lambda row: row["bind_now"]),
    ("NX", "nx_all", aggregate.BINARY, lambda row: row["nx"]),
    ("CET IBT", "cet_ibt_all", aggregate.BINARY, lambda row: row["cet_ibt"]),
    ("CET SHSTK", "cet_shstk_all", aggregate.BINARY, lambda row: row["cet_shstk"]),
)


def covered(row, field):
    return row[field] == "fortified" if field == "fortify_status" else row[field]


def package_coverage(group):
    return [aggregate.estimates(group, select, lambda row: covered(row, field))
            for _, field, select, _ in COVERAGE]


def percent(part, total):
    return 100 * part / total if total else float("nan")


def save(fig, destination, stem):
    for suffix in ("png", "svg"):
        path = destination / f"{stem}.{suffix}"
        with tempfile.NamedTemporaryFile(dir=destination, suffix=f".{suffix}", delete=False) as scratch:
            temp_path = Path(scratch.name)
        try:
            metadata = {"Date": None} if suffix == "svg" else None
            fig.savefig(temp_path, dpi=170, format=suffix, metadata=metadata)
            temp_path.chmod(0o644)
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)


def heading(fig, title, subtitle):
    fig.suptitle(title, x=0.055, y=0.965, ha="left", fontsize=20, fontweight="bold", color="#172B3A")
    fig.text(0.055, 0.965, "\n\n" + subtitle, color="#42596A", fontsize=10, ha="left", va="top")


def coverage_bars(plt, packages, output):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.4), sharex=True)
    fig.subplots_adjust(left=0.13, right=0.96, top=0.82, bottom=0.10, hspace=0.45, wspace=0.1)
    heading(fig, "Hardening coverage in native packages",
            "All eligible images in a project must carry the marker. Labels show covered / eligible projects.")
    for index, (ecosystem, title) in enumerate(ECOSYSTEMS.items()):
        subset = [row for row in packages if row["ecosystem"] == ecosystem and row["headline"]]
        for col, (view, label) in enumerate((("first_party", "first-party"), ("bundled", "bundled"))):
            ax = axes[index, col]
            group = [(row, row if view == "first_party" else row["bundled"]) for row in subset]
            stats = package_coverage(group)
            y = list(range(len(COVERAGE)))
            observed = [percent(a, b) for a, b, _, _ in stats]
            weighted = [percent(c, d) for _, _, c, d in stats]
            ax.barh(y, observed, height=0.56, color="#3982B8")
            ax.scatter(weighted, y, color="#1B3E52", marker="D", zorder=3, s=20, edgecolor="white", linewidth=0.6,
                       clip_on=False)
            for position, (count, total, _, _) in enumerate(stats):
                ax.text(105, position, f"{count:,}/{total:,}" if total else "—", ha="left", va="center",
                        fontsize=8.5, color="#364D5D")
            ax.set_title(f"{title} · {label}", loc="left", fontweight="bold")
            ax.set_yticks(y, [item[0] for item in COVERAGE])
            ax.tick_params(axis="y", labelleft=col == 0, length=0)
            ax.set_ylim(len(y) - 0.5, -0.7)
            ax.set_xlim(0, 124)
            ax.set_xticks(range(0, 101, 25), [f"{x}%" for x in range(0, 101, 25)])
            ax.xaxis.grid(True, color="#DFE8EF", linewidth=0.7)
            ax.set_axisbelow(True)
    fig.text(0.13, 0.035, "Blue bars · project count   ◆ download-weighted   |   Canary uses C/C++ projects."
             " FORTIFY uses projects with applicable imports.",
             fontsize=9.5, color="#42596A")
    save(fig, output, "coverage-by-ecosystem")
    plt.close(fig)


def compiler_coverage(plt, views, output):
    grouped = defaultdict(lambda: defaultdict(list))
    for (ecosystem, _), project in views.items():
        for row in project["headline"]:
            if row["owner"] == "first_party" and row["is_c_cpp"]:
                grouped[ecosystem][aggregate.compiler_group(row)].append(row)
    counts = {ecosystem: len(rows) for ecosystem, rows in grouped.items()}
    fig, axes = plt.subplots(2, 1, figsize=(12.4, 10.0),
                             gridspec_kw={"height_ratios": [max(counts.get(e, 0), 2) for e in ECOSYSTEMS]})
    fig.subplots_adjust(left=0.30, right=0.975, top=0.84, bottom=0.08, hspace=0.44)
    heading(fig, "Hardening coverage by compiler signature",
            "First-party headline C/C++ binaries. Each cell shows protected / eligible binaries within the group.")
    for ax, (ecosystem, title) in zip(axes, ECOSYSTEMS.items()):
        data = grouped[ecosystem]
        groups = sorted(data, key=lambda name: (-len(data[name]), name))
        ax.set_title(title, loc="left", fontweight="bold")
        if not groups:
            ax.text(0.5, 0.5, "No eligible binaries", ha="center", va="center")
            ax.set_axis_off()
            continue
        matrix = []
        for group in groups:
            binaries = data[group]
            relevant = [row for row in binaries if row["fortify_status"] in aggregate.FORTIFY[:-1]]
            matrix.append([(sum(measure(row) for row in members), len(members))
                           for index, (_, _, _, measure) in enumerate(COVERAGE)
                           for members in [relevant if index == 1 else binaries]])
        ax.imshow([[percent(a, b) for a, b in row] for row in matrix],
                  aspect="auto", cmap="Blues", vmin=0, vmax=100, interpolation="none")
        for y, row in enumerate(matrix):
            for x, (count, total) in enumerate(row):
                ax.text(x, y, f"{count:,}/{total:,}" if total else "—", ha="center", va="center",
                        color="white" if percent(count, total) >= 64 else "#16324A", fontsize=8.3)
        labels = [group.replace(" signature", "").replace(" + Red Hat ", " + ") for group in groups]
        ax.set_yticks(range(len(groups)), labels, fontsize=8.2)
        ax.set_xticks(range(len(COVERAGE)), [item[0] for item in COVERAGE])
        ax.tick_params(length=0)
    fig.text(0.055, 0.026, "Darker cells indicate higher coverage. Compiler comments can come from individual linked objects.",
             fontsize=9.5, color="#42596A")
    save(fig, output, "coverage-by-compiler")
    plt.close(fig)


def rank_deciles(plt, packages, output):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 6.0), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.97, top=0.79, bottom=0.23, wspace=0.14)
    heading(fig, "Hardening coverage by download rank",
            "First-party headline projects, split into ten groups by manifest rank within each ecosystem.")
    markers = ("o", "s", "^", "x", "v", "+", "D")
    for ax, (ecosystem, title) in zip(axes, ECOSYSTEMS.items()):
        projects = sorted((row for row in packages if row["ecosystem"] == ecosystem and row["binary_count"]),
                          key=lambda row: (row["rank"], row["name"]))
        size = len(projects)
        bins = [projects[i * size // 10:(i + 1) * size // 10] for i in range(10)]
        values = [package_coverage([(row, row) for row in group]) for group in bins]
        for i, (item, color, marker) in enumerate(zip(COVERAGE, COLORS, markers)):
            points = [percent(group[i][0], group[i][1]) for group in values]
            ax.plot(range(1, 11), points, color=color, marker=marker, markersize=5,
                    linestyle=("--" if i in (3, 6) else "-"), linewidth=1.5, label=item[0])
        ax.set_title(f"{title} · {size:,} projects", loc="left", fontweight="bold")
        ax.set_xticks(range(1, 11))
        ax.set_xlabel("Rank decile (1 = highest downloads)")
        ax.set_yticks(range(0, 101, 25), [f"{value}%" for value in range(0, 101, 25)])
        ax.set_ylim(-4, 104)
        ax.yaxis.grid(True, color="#DFE8EF", linewidth=0.7)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Eligible projects covered")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=7, frameon=False, bbox_to_anchor=(0.51, 0.085))
    fig.text(0.085, 0.035, "Canary uses C/C++ projects. FORTIFY uses projects with applicable imports. "
             "A missing point marks an empty eligible group.", fontsize=9.5, color="#42596A")
    save(fig, output, "coverage-by-download-rank")
    plt.close(fig)


def attribution_share(plt, rows, output):
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 6.4))
    fig.subplots_adjust(left=0.18, right=0.97, top=0.75, bottom=0.18, wspace=0.47)
    heading(fig, "Share of gap packages by build tool",
            "One primary tool per labeled gap package. Each panel includes packages without a tool label.")
    for ax, (ecosystem, title) in zip(axes, ECOSYSTEMS.items()):
        members = [row for row in rows if row["ecosystem"] == ecosystem]
        tools = Counter(row["tool"] for row in members)
        titles = sorted(tools, key=lambda tool: (-tools[tool], tool or ""))
        ax.set_title(f"{title} · {len(members):,} labeled packages", loc="left", fontweight="bold", pad=12)
        stats = [aggregate.weighted_counts(members, lambda row: row["tool"] == tool) for tool in titles]
        for index, (color, label) in enumerate(zip(COLORS, ("Package share", "Download share"))):
            for y, stat in enumerate(stats):
                value = percent(*stat[index * 2:index * 2 + 2])
                position = y + 0.17 * (index * 2 - 1)
                ax.barh(position, value, height=0.28, color=color, label=label if y == 0 else None)
                ax.text(value + 1.2, position, f"{value:.1f}%" if index else f"{stat[0]:,}/{stat[1]:,}",
                        va="center", fontsize=8.8, color="#364D5D")
        ax.set_yticks(range(len(titles)), [tool or "No tool label" for tool in titles], fontsize=9)
        ax.invert_yaxis()
        ax.set_xticks(range(0, 101, 20), [f"{x}%" for x in range(0, 101, 20)])
        ax.set_xlim(0, 108)
        ax.tick_params(axis="y", length=0)
        ax.xaxis.grid(True, color="#DFE8EF", linewidth=0.7)
        ax.set_axisbelow(True)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.53, 0.045))
    save(fig, output, "gap-share-by-build-tool")
    plt.close(fig)


def cumulative_changes(plt, rows, output):
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.9), sharey=True)
    fig.subplots_adjust(left=0.10, right=0.97, top=0.75, bottom=0.24, wspace=0.14)
    heading(fig, "Gap packages reached by toolchain changes",
            "Cumulative coverage among agent-labeled packages. A package counts when the change reaches its build.")
    for ax, (ecosystem, title) in zip(axes, ECOSYSTEMS.items()):
        members = [row for row in rows if row["ecosystem"] == ecosystem]
        steps = aggregate.change_coverage(members)
        ax.set_title(f"{title} · {len(members):,} labeled packages", loc="left", fontweight="bold", pad=12)
        for index, (color, label) in enumerate(zip(COLORS, ("Package share", "Download share"))):
            for x, (_, stat) in enumerate(steps):
                value = percent(*stat[index * 2:index * 2 + 2])
                position = x + 0.19 * (index * 2 - 1)
                ax.bar(position, value, width=0.32, color=color, label=label if x == 0 else None)
                if stat[1]:
                    ax.text(position, value + 1.4, f"{value:.1f}%", ha="center", fontsize=9)
        ax.set_xticks(range(len(steps)), [step for step, _ in steps])
        ax.set_yticks(range(0, 101, 25), [f"{y}%" for y in range(0, 101, 25)])
        ax.set_ylim(0, 105)
        ax.tick_params(axis="x", length=0)
        ax.yaxis.grid(True, color="#DFE8EF", linewidth=0.7)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Labeled gap packages or downloads")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.53, 0.10))
    fig.text(0.10, 0.06, "A · manylinux/cibuildwheel opt-in     B · node-gyp opt-in     C · maturin/cc-rs linker flags",
             fontsize=9.5, color="#42596A")
    save(fig, output, "fixed-by-toolchain-changes")
    plt.close(fig)


def ecosystem_gaps(plt, comparison, rows, output):
    group_styles = dict(zip(comparison.GROUPS, zip(COLORS, ("o", "s", "D"))))
    positions = {}
    headings = {}
    cursor = 0
    for group in comparison.GROUPS:
        headings[group] = cursor
        cursor += 0.76
        for key, ecosystem in comparison.ECOSYSTEMS.items():
            if ecosystem.group == group:
                positions[key] = cursor
                cursor += 1
        cursor += 0.22

    fig, axes = plt.subplots(1, 2, figsize=(12.6, 8.0), sharey=True)
    fig.subplots_adjust(left=0.19, right=0.96, top=0.82, bottom=0.15, wspace=0.14)
    heading(fig, "Native hardening gaps by build model",
            "Share of headline packages with at least one eligible ELF missing the marker.")
    for ax, metric in zip(axes, ("Canary missing", "Full RELRO missing")):
        control = [percent(*rows[key]["rates"][metric][0]) for key, ecosystem in comparison.ECOSYSTEMS.items()
                   if ecosystem.group == "Distro" and rows[key]["headline"] and rows[key]["libc"] == "glibc"]
        if control:
            ax.axvspan(min(control), max(control), color="#E6EBF2", zorder=0)
        for key, ecosystem in comparison.ECOSYSTEMS.items():
            color, shape = group_styles[ecosystem.group]
            count, total = rows[key]["rates"][metric][0]
            y = positions[key]
            if not total:
                ax.text(1, y, "0 eligible glibc packages", va="center", fontstyle="italic",
                        fontsize=8.8, color="#516677")
                continue
            value = percent(count, total)
            if rows[key]["libc"] == "musl":
                ax.scatter(value, y, marker=shape, s=38, facecolors="none", edgecolors=color,
                           linewidth=1.4, zorder=3, clip_on=False)
            else:
                ax.scatter(value, y, marker=shape, s=32, color=color, zorder=3)
            ax.annotate(f"{count:,}/{total:,}", xy=(value, y), xytext=(6, 0), textcoords="offset points",
                        va="center", fontsize=8.6, color="#364D5D")
        for y in headings.values():
            ax.axhline(y + 0.37, color="#DFE8EF", linewidth=0.65)
        ax.set_title(metric, loc="left", fontweight="bold", pad=12)
        ax.set_ylim(cursor - 0.4, -0.45)
        ax.set_xlim(0, 115)
        ax.set_xticks(range(0, 101, 25), [f"{value}%" for value in range(0, 101, 25)])
        ax.set_yticks([*positions.values(), *headings.values()])
        ax.tick_params(axis="y", length=0)
        ax.xaxis.grid(True, color="#DFE8EF", linewidth=0.7)
        ax.set_axisbelow(True)
    left = axes[0]
    left.set_yticklabels([comparison.ECOSYSTEMS[key].name for key in positions] + list(headings))
    for label, group in zip(left.get_yticklabels()[-len(headings):], headings):
        label.set_fontweight("bold")
        label.set_color(group_styles[group][0])
    fig.text(0.19, 0.075, "Shaded area · observed glibc distro range. Open diamond · Alpine musl.",
             fontsize=9.5, color="#42596A")
    fig.text(0.19, 0.046,
             "PyPI and npm use first-party C/C++ for canaries and all first-party ELF for full RELRO.",
             fontsize=9.5, color="#42596A")
    save(fig, output, "ecosystem-hardening-gaps")
    plt.close(fig)


def ecosystem_canary_sensitivity(plt, comparison, rows, output):
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 7.7), sharey=True)
    fig.subplots_adjust(left=0.18, right=0.97, top=0.80, bottom=0.17, wspace=0.17)
    heading(fig, "Canary gaps under stricter eligibility rules",
            "Labels show missing / eligible. Package and binary denominators change with the rules.")
    titles = ("Package scope", "Identified C/C++ binaries")
    series = (
        (("any_baseline", "Original any missing"), ("any_cpp", "Any identified C/C++"),
         ("all_cpp", "All identified C/C++")),
        (("binary_cpp", "All identified C/C++ ELF"), ("binary_candidate", "With import or function evidence")),
    )
    for number, (ax, title, entries) in enumerate(zip(axes, titles, series)):
        ax.set_title(title, loc="left", fontweight="bold")
        for index, (series_key, label) in enumerate(entries):
            color = COLORS[index]
            for y, key in enumerate(comparison.ECOSYSTEMS):
                counts = rows[key]["canary_comparison"][series_key]
                count, denominator = counts[0] if number == 0 else counts
                if not denominator:
                    continue
                position = y + (index - (len(entries) - 1) / 2) * 0.25
                value = percent(count, denominator)
                ax.scatter(value, position, color=color, marker=("o", "s", "D")[index],
                           s=17, label=label if y == 0 else None)
                ax.annotate(f"{count:,}/{denominator:,}", (value, position), xytext=(5, 0),
                            textcoords="offset points", fontsize=7, va="center", color="#364D5D")
        ax.set_yticks(range(len(rows)), [eco.name for eco in comparison.ECOSYSTEMS.values()])
        ax.set_ylim(len(rows) - 0.55, -0.55)
        ax.set_xlim(0, 113)
        ax.set_xticks(range(0, 101, 25), [f"{value}%" for value in range(0, 101, 25)])
        ax.tick_params(axis="y", length=0)
        ax.xaxis.grid(True, color="#DFE8EF", linewidth=0.7)
        ax.set_axisbelow(True)
        ax.legend(loc="upper left", bbox_to_anchor=(-0.01, -0.065), frameon=False, fontsize=8)
    save(fig, output, "ecosystem-canary-sensitivity")
    plt.close(fig)


def compiler_ownership(plt, output):
    fig, ax = plt.subplots(figsize=(12.3, 5.3))
    fig.subplots_adjust(left=0.055, right=0.95, top=0.77, bottom=0.09)
    heading(fig, "Who runs the compiler",
            "Build ownership for the binaries in the census, plus the RubyGems source-install route.")
    ax.set_axis_off()
    separator = "#D8E3EC"
    stages = (
        ("Publisher CI", "Wheel, prebuild, native asset or platform gem", "PyPI · npm · Maven · NuGet · RubyGems", COLORS[0]),
        ("Central build farm", "Feedstock package or bottle", "conda-forge · Homebrew", COLORS[1]),
        ("Distro build farm", "Distribution binary package", "Debian · Ubuntu · Fedora · Alpine", COLORS[2]),
        ("User at install", "Local extension built by mkmf", "RubyGems source gem · outside headline", "#637582"),
    )
    ax.text(0.023, 1.03, "Compiler operator", transform=ax.transAxes, fontweight="bold", color="#42596A")
    ax.text(0.34, 1.03, "Build output", transform=ax.transAxes, fontweight="bold", color="#42596A")
    ax.text(0.705, 1.03, "Distribution", transform=ax.transAxes, fontweight="bold", color="#42596A")
    for index, (operator, built, ecosystem, color) in enumerate(stages):
        top = 0.96 - index * 0.245
        ax.plot((0, 1), (top, top), transform=ax.transAxes, color=separator, linewidth=0.8)
        y = top - 0.113
        ax.plot((0.023, 0.044), (y, y), transform=ax.transAxes, color=color, linewidth=4, solid_capstyle="round")
        ax.text(0.062, y, operator, transform=ax.transAxes, va="center", fontweight="bold", fontsize=11)
        ax.text(0.34, y, built, transform=ax.transAxes, va="center", fontsize=10)
        ax.text(0.705, y, ecosystem, transform=ax.transAxes, va="center", fontsize=10)
    save(fig, output, "ecosystem-compiler-ownership")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Plot the binary hardening census.")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--reports-dir", type=Path, default=ROOT / "reports")
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "charts")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    scratch = args.data_dir / "tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as config:
        os.environ["MPLCONFIGDIR"] = config
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        matplotlib.rcParams.update({
            "font.family": "DejaVu Sans", "font.size": 10, "text.color": "#20384A",
            "axes.spines.top": False, "axes.spines.right": False,
            "axes.spines.left": False, "axes.spines.bottom": False,
            "axes.labelcolor": "#20384A", "xtick.color": "#42596A", "ytick.color": "#42596A",
            "figure.facecolor": "#FAFCFD", "axes.facecolor": "#FAFCFD", "svg.hashsalt": "hardening-census",
            "svg.fonttype": "none",
        })
        packages, _, _, views, _, _, _ = aggregate.gather(args.data_dir)
        coverage_bars(plt, packages, args.output)
        compiler_coverage(plt, views, args.output)
        rank_deciles(plt, packages, args.output)
        path = args.data_dir / "results" / "attribution.jsonl"
        if path.exists():
            labels = aggregate.read_jsonl(path)
            attribution_share(plt, labels, args.output)
            cumulative_changes(plt, labels, args.output)
        else:
            print("Build-tool chart skipped because attribution.jsonl is absent.")
        if (args.data_dir / "results" / "eco").is_dir():
            import compare

            rows, _ = compare.collect(args.data_dir, args.reports_dir)
            ecosystem_gaps(plt, compare, rows, args.output)
            ecosystem_canary_sensitivity(plt, compare, rows, args.output)
            compiler_ownership(plt, args.output)
    print(f"Saved PNG and SVG charts in {args.output}")


if __name__ == "__main__":
    main()
