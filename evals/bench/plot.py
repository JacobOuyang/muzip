"""Plots MuZip's trade-off on the V* questions that every setting has run: share right against texts, estimated
answer time over SMS, and bytes, next to WebP and the photo sent whole. Reads the kept results (run.py), makes no
model calls. Needs matplotlib (a dev tool, not in requirements.txt: .venv/bin/pip install matplotlib).

    .venv/bin/python evals/bench/plot.py            # -> evals/bench/tradeoff.png, evals/bench/times.png
"""
import glob
import json
import os
import statistics
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ARGS, sys.argv = sys.argv, sys.argv[:1]
import run  # noqa: E402
sys.argv = ARGS

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

VSTAR = os.path.join(run.OUT, "vstar")
INK, INK2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#fcfcfb"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
NEW = [("-woff", "boxes as asked (shipped)"), ("-whigh", "wide boxes at high detail"), ("-wsearch", "wide boxes as grey search views")]
LOOP = "5811a5907a"  # the loop the three were run on (run.py --limit 40 --wide off|high|search); --loop <hash> for another
OLD = [("-s192-h384-v8-b360", "always 192 px"), ("-s256-h512-v8-b640", "always 256 px"),
       ("-s256-h512-v16-b1600", "always 256 px, 16 looks"), ("-s128-h256-v16-b480", "128 px, 16 looks")]
# label offsets (points), placed by eye so nothing overlaps
NEW_AT = {"boxes as asked (shipped)": (9, -11), "wide boxes at high detail": (-9, 11), "wide boxes as grey search views": (9, 0)}
OLD_AT = {"always 192 px": (8, -2), "always 256 px": (8, 7), "always 256 px, 16 looks": (8, -9), "128 px, 16 looks": (-8, 6)}
OLD_LOOP = "18538b7d14"  # the sweep's loop (evals/bench/RESULTS.md)


def rows(tag, ids):
    d = os.path.join(VSTAR, tag)
    out = [json.load(open(os.path.join(d, i))) for i in ids if os.path.exists(os.path.join(d, i))]
    return out if len(out) == len(ids) else None


def point(rs):
    t = [run.answer_time(r) for r in rs]
    return {"right": 100 * sum(r["score"] for r in rs) / len(rs), "texts": statistics.median(r.get("texts", 0) for r in rs),
            "kb": statistics.median(r.get("bytes", 0) for r in rs) / 1000,
            "time": statistics.median(t) if all(t) else None, "times": t if all(t) else None}


def main():
    tag = sys.argv[sys.argv.index("--loop") + 1] if "--loop" in sys.argv else LOOP
    ids = sorted(os.path.basename(f) for f in glob.glob(os.path.join(VSTAR, "muzip", tag + NEW[0][0], "*.json")))
    if not ids:
        sys.exit("no results for loop %s: run run.py --limit 40 first" % tag)
    new = [(label, point(rows("muzip/" + tag + suffix, ids))) for suffix, label in NEW if rows("muzip/" + tag + suffix, ids)]
    old = [(label, point(rows("muzip/" + OLD_LOOP + suffix, ids))) for suffix, label in OLD if rows("muzip/" + OLD_LOOP + suffix, ids)]
    webp = [(b, point(rows("webp@%d/v1" % b, ids))) for b in (4000, 8000, 16000, 32000, 64000, 128000) if rows("webp@%d/v1" % b, ids)]
    full = point(rows("full/v1", ids))

    plt.rcParams.update({"font.family": "Helvetica", "font.size": 11, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), sharey=True, facecolor=SURFACE)
    panels = [("texts", "Texts per question (SMS parts, median)", False),
              ("time", "Estimated answer time over SMS (s, median)", False),
              ("kb", "Bytes sent (KB, median, log scale)", True)]
    for ax, (key, xlabel, log) in zip(axes, panels):
        ax.set_facecolor(SURFACE)
        ax.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.axhline(full["right"], color=MUTED, linewidth=1.2, linestyle=(0, (4, 3)))
        ax.text(0.01, full["right"] - 1.2, "photo sent whole: %.0f%% (%.0f KB)" % (full["right"], full["kb"]),
                transform=ax.get_yaxis_transform(), va="top", color=INK2, fontsize=9.5)
        for label, p in old:
            if p[key] is not None:
                ax.scatter(p[key], p["right"], s=55, color=MUTED, edgecolor=SURFACE, linewidth=2, zorder=3)
                if key == "texts":  # named once; the same points sit in the bytes panel
                    ax.annotate(label, (p[key], p["right"]), xytext=OLD_AT[label], textcoords="offset points", color=INK2,
                                fontsize=8.5, ha="left" if OLD_AT[label][0] > 0 else "right")
        if key == "kb" and webp:
            ax.plot([p["kb"] for _, p in webp], [p["right"] for _, p in webp], color=ORANGE, linewidth=2, zorder=2)
            ax.scatter([p["kb"] for _, p in webp], [p["right"] for _, p in webp], s=55, color=ORANGE, edgecolor=SURFACE, linewidth=2, zorder=3)
            ax.annotate("whole photo in WebP", (webp[-1][1]["kb"], webp[-1][1]["right"]), xytext=(-8, 9), ha="right",
                        textcoords="offset points", color=INK2, fontsize=9)
        for label, p in new:
            if p[key] is not None:
                ax.scatter(p[key], p["right"], s=90, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=4)
                ax.annotate(label, (p[key], p["right"]), xytext=NEW_AT[label], textcoords="offset points", color=INK,
                            fontsize=9.5, ha="left" if NEW_AT[label][0] > 0 else "right", va="center")
        ax.set_xlabel(xlabel)
        if log:
            ax.set_xscale("log")
            ax.set_xlim(2, 200)
            ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: "%g" % v))
        else:
            ax.set_xlim(left=0, right=ax.get_xlim()[1] * 1.35)
    axes[0].set_ylabel("Right on %d V* questions (%%)" % len(ids))
    axes[0].set_ylim(0, 105)
    handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=9, color=c, markeredgecolor=SURFACE) for c in (BLUE, MUTED, ORANGE)]
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.text(0.01, 0.97, "MuZip on V*: right answers against texts, time and bytes", ha="left", va="top", color=INK, fontsize=14)
    fig.legend(handles, ["MuZip, this loop (answer time estimated)", "MuZip, earlier sweep (no time recorded)", "WebP"],
               loc="upper left", bbox_to_anchor=(0.005, 0.925), ncol=3, frameon=False, fontsize=10, labelcolor=INK2)
    fig.savefig(os.path.join(HERE, "tradeoff.png"), dpi=150, bbox_inches="tight", facecolor=SURFACE)

    # Every question's estimated answer time, per setting of this loop
    fig, ax = plt.subplots(figsize=(9, 3.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    ax.grid(True, axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    shown = [(label, p) for label, p in new if p["times"]]
    for y, (label, p) in enumerate(shown):
        rs = rows("muzip/" + tag + dict((l, s) for s, l in NEW)[label], ids)
        for r, t in zip(rs, p["times"]):
            ax.scatter(t, y + (zlib.crc32(r["id"].encode()) % 100 - 50) / 250, s=26, color=AQUA if r["score"] else MUTED, alpha=0.85,
                       edgecolor=SURFACE, linewidth=1, zorder=3)
        ax.plot([p["time"]] * 2, [y - 0.3, y + 0.3], color=INK, linewidth=2, zorder=4)
        ax.annotate("median %.0f s, %.0f%% right" % (p["time"], p["right"]), (p["time"], y + 0.3), xytext=(4, 2),
                    textcoords="offset points", color=INK, fontsize=9)
    ax.set_yticks(range(len(shown)), [label for label, _ in shown])
    ax.set_ylim(-0.6, len(shown) - 0.3)
    ax.set_xlabel("Estimated seconds from asking to the answer, over SMS (one dot per question)")
    ax.set_xlim(left=0)
    handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=7, color=c) for c in (AQUA, MUTED)]
    ax.legend(handles, ["right", "wrong or can't tell"], loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=9, labelcolor=INK2)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "times.png"), dpi=150, bbox_inches="tight", facecolor=SURFACE)
    for label, p in new + old:
        print("%-36s right %3.0f%%  texts %5.1f  KB %5.1f  time %s" % (label, p["right"], p["texts"], p["kb"],
                                                                   "%.0f s" % p["time"] if p["time"] else "-"))


if __name__ == "__main__":
    main()
