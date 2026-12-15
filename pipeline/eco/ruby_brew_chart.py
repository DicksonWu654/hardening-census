import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.append(str(Path(__file__).resolve().parent))
from summarize import headline
from transport import Budget, PIPELINE, SCRATCH, paths, read_rows

METRICS = (
    ("Stack canary", lambda row: row["canary"]),
    ("Any checked FORTIFY import", lambda row: row["fortify_status"] in {"fortified", "partial"}),
    ("Full RELRO", lambda row: row["relro"] == "full"),
    ("NX stack marker", lambda row: row["nx"]),
    ("CET IBT", lambda row: row["cet_ibt"]),
    ("CET SHSTK", lambda row: row["cet_shstk"]),
)


def main():
    Budget().check()
    with tempfile.TemporaryDirectory(prefix="homebrew-rubygems-chart-", dir=SCRATCH) as cache:
        os.environ["MPLCONFIGDIR"] = cache
        render()


def render():
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import PercentFormatter

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.hashsalt": "ruby-brew"})
    fig, ax = plt.subplots(figsize=(9, 4.8), layout="constrained")
    positions = list(range(len(METRICS)))
    for ecosystem, name, offset, color in (
        ("rubygems", "RubyGems", -0.18, "#773450"),
        ("homebrew", "Homebrew", 0.18, "#16696b"),
    ):
        results, manifest = paths(ecosystem)
        expected = {(row["artifact"], row["sha256"]) for row in read_rows(manifest)}
        done = {(row["artifact"], row["sha256"]) for row in read_rows(results / "done.jsonl")}
        if expected != done or not done:
            raise ValueError(f"{ecosystem} scan is incomplete")
        rows = [row for row in read_rows(results / "elf.jsonl") if headline(row, ecosystem)]
        total = len(rows)
        counts = [sum(check(row) for row in rows) for _, check in METRICS]
        rates = [count / total for count in counts]
        bars = ax.barh([x + offset for x in positions], rates, height=0.31, color=color,
                       label=f"{name} ({total:,} ELF files)")
        ax.bar_label(bars, [f"{rate:.1%}" for rate in rates], padding=4, fontsize=9)
    ax.set_title("Hardening evidence in x86-64 Linux glibc-targeted binaries", loc="left", fontweight="bold", pad=14)
    ax.set_yticks(positions, [label for label, _ in METRICS])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12)
    ax.set_xticks([0, .25, .5, .75, 1.0])
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    ax.set_xlabel("Share of eligible ELF files")
    ax.grid(axis="x", alpha=.22)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.2), ncols=2, frameon=False)
    output = PIPELINE.parent / "reports" / "eco" / "ruby-brew-hardening.svg"
    fig.savefig(output, metadata={"Date": None})
    print(output)


if __name__ == "__main__":
    main()
