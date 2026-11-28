"""Charts of MuZip on V* Bench for someone who has never seen it: one question per chart, the answer in its title.
Reads the kept results of the 40-question runs (run.py --limit 40 --wide off|high|search); makes no model calls.
Needs matplotlib (a dev tool, not in requirements.txt: .venv/bin/pip install matplotlib).

    .venv/bin/python evals/bench/plot.py      # -> evals/bench/charts/*.png
"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ARGS, sys.argv = sys.argv, sys.argv[:1]
import run  # noqa: E402
sys.argv = ARGS

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = os.path.join(HERE, "charts")
VSTAR = os.path.join(run.OUT, "vstar")
LOOP = "5811a5907a"  # the loop the three settings were run on; --loop <hash> for another
INK, INK2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#fcfcfb"
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
SETTINGS = [("-woff", "Fixed detail", BLUE), ("-whigh", "Adaptive detail", AQUA)]  # (-wsearch, a grey variant: RESULTS.md)
SAT_PER_PART = 30.0  # seconds a satellite text takes at best (Apple: ~30 s with a clear view of the sky)
# What the three settings are, for readers (closer.WIDE_AS). A close-up of a big area (wider or taller than a quarter of
# the photo) is Muse searching for something; the settings differ only in how that close-up is sent.
EXPLAIN = {"Fixed detail": "every close-up is 128 pixels across, unless Muse asks for more detail itself (the default)",
           "Adaptive detail": "when Muse asks to look over a big area (over a quarter of the photo), that close-up is sent\n"
                             "        256 pixels across instead of 128, so small things in it show twice as big"}
FOOT = "Fixed detail: every close-up 128 pixels across.  Adaptive detail: close-ups of big areas sent 256 pixels across."


def footnote(fig):
    fig.text(0.012, 0.015, FOOT, ha="left", va="bottom", fontsize=9, color=INK2)


def rows(tag, ids):
    d = os.path.join(VSTAR, tag)
    out = [json.load(open(os.path.join(d, i))) for i in ids if os.path.exists(os.path.join(d, i))]
    return out if len(out) == len(ids) else None


def style(ax, grid="y"):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=INK2)
    if grid:
        ax.grid(True, axis=grid, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def titled(fig, title, subtitle):
    fig.text(0.012, 0.975, title, ha="left", va="top", fontsize=15, color=INK, weight="bold")
    fig.text(0.012, 0.905, subtitle, ha="left", va="top", fontsize=10.5, color=INK2, linespacing=1.4)


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, name), dpi=150, facecolor=SURFACE)
    plt.close(fig)


def main():
    loop = ARGS[ARGS.index("--loop") + 1] if "--loop" in ARGS else LOOP
    ids = sorted(os.path.basename(f) for f in glob.glob(os.path.join(VSTAR, "muzip", loop + SETTINGS[0][0], "*.json")))
    if not ids:
        sys.exit("no results for loop %s: run run.py --limit 40 --wide off first" % loop)
    n = len(ids)
    runs = {name: (rows("muzip/" + loop + suffix, ids), colour) for suffix, name, colour in SETTINGS if rows("muzip/" + loop + suffix, ids)}
    right = {name: 100 * sum(r["score"] for r in rs) / n for name, (rs, _) in runs.items()}
    full = rows("full/v1", ids)
    webp = [(b, rows("webp@%d/v1" % b, ids)) for b in (4000, 8000, 16000, 32000, 64000, 128000)]
    webp = [(b, rs) for b, rs in webp if rs]
    plt.rcParams.update({"font.family": "Helvetica", "font.size": 11})

    # 1. Against ordinary compression
    fig, ax = plt.subplots(figsize=(10, 5.6), facecolor=SURFACE)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.78, bottom=0.12)
    style(ax, grid="both")
    full_right = 100 * sum(r["score"] for r in full) / n
    full_kb = statistics.mean(r["bytes"] for r in full) / 1000  # averages everywhere, per question
    ax.axhline(full_right, color=MUTED, linewidth=1.3, linestyle=(0, (4, 3)))
    ax.text(129, full_right - 2, "The full photo: %.0f%% right, but %.0f KB" % (full_right, full_kb), ha="right", va="top", color=INK2, fontsize=10)
    xs = [statistics.mean(r["bytes"] for r in rs) / 1000 for _, rs in webp]
    ys = [100 * sum(r["score"] for r in rs) / n for _, rs in webp]
    ax.plot(xs, ys, color=ORANGE, linewidth=2.2, zorder=2)
    ax.scatter(xs, ys, s=60, color=ORANGE, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax.annotate("The whole photo, compressed smaller (WebP)", (xs[2], ys[2]), xytext=(10, -6), textcoords="offset points",
                color=INK, fontsize=10.5, va="top")
    for name in ("Fixed detail", "Adaptive detail"):
        rs, _ = runs[name]
        x, y = statistics.mean(r["bytes"] for r in rs) / 1000, right[name]
        ax.scatter(x, y, s=130, color=BLUE, edgecolor=SURFACE, linewidth=2.5, zorder=4)
        ax.annotate("MuZip, %s\n%.0f%% right with %.0f KB" % (name.lower(), y, x), (x, y), xytext=(12, 4 if name == "Fixed detail" else 8),
                    textcoords="offset points", color=INK, fontsize=10.5, va="center")
    ax.set_xlim(0, 130)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Kilobytes sent per question (average)", color=INK2)
    ax.set_ylabel("Questions answered right (%)", color=INK2)
    titled(fig, "MuZip gets more right per byte than compressing the photo",
           "%d questions about small things in large photos (V* Bench). MuZip sends a tiny sketch, then only the close-ups the AI\n"
           "asks for; compressing sends the whole photo at lower quality. The same AI (Muse Spark) answers every time." % n)
    save(fig, "1_vs_compression.png")

    # 2. The settings: right answers and texts
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.6), facecolor=SURFACE)
    fig.subplots_adjust(left=0.17, right=0.97, top=0.6, bottom=0.11, wspace=0.12)
    names = list(runs)[::-1]
    texts = {name: statistics.mean(r["texts"] for r in runs[name][0]) for name in names}
    for ax, (vals, fmt, label, lim) in zip(axes, [(right, "%.0f%%", "Answered right", 100),
                                                    (texts, "%.0f", "Text messages per question (average)", 200)]):
        style(ax, grid="x")
        ax.barh(range(len(names)), [vals[k] for k in names], color=[runs[k][1] for k in names], height=0.56)
        for i, k in enumerate(names):
            ax.text(vals[k] + lim * 0.015, i, fmt % vals[k], va="center", color=INK, fontsize=11)
        ax.set_xlim(0, lim * 1.12)
        if fmt.endswith("%%"):
            ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
        ax.set_title(label, loc="left", color=INK, fontsize=11.5, pad=8)
    axes[1].set_yticks([])
    axes[0].set_yticks(range(len(names)), names, color=INK, fontsize=11)
    titled(fig, "Sending sharper close-ups gets more right, but costs more texts",
           "MuZip first sends a tiny sketch; the AI then asks for close-ups, often of a big area while it searches. Two ways to send those:\n"
           + "\n".join("  %s: %s" % (k, EXPLAIN[k]) for k in runs) + "\n"
           "A text message is one SMS of up to 160 characters, which is what a phone plan or Twilio counts.")
    save(fig, "2_settings.png")

    # 3. Where the time goes (per question, averaged), from the SMS timings measured in run.py
    parts = [("Your phone sending its texts", lambda r: r["messages"] * run.PER_TEXT + r["rounds"] * run.UP_FIRST, "#9ec5f4"),
             ("Muse looking and deciding", lambda r: r["rounds"] * run.SERVER, "#5598e7"),
             ("Muse's replies arriving", lambda r: (r["rounds"] - 1) * max(run.DOWN, run.PAUSE) + run.DOWN, "#2a78d6"),
             ("Re-sending lost texts (rough: 1 lost of 34 so far)", lambda r: r["messages"] * run.LOSS * run.LOST, "#184f95")]
    fig, ax = plt.subplots(figsize=(10, 4.2), facecolor=SURFACE)
    fig.subplots_adjust(left=0.17, right=0.97, top=0.62, bottom=0.23)
    style(ax, grid="x")
    for i, k in enumerate(names):
        left = 0
        for label, f, colour in parts:
            v = statistics.mean(f(r) for r in runs[k][0])
            ax.barh(i, v, left=left, color=colour, height=0.56, edgecolor=SURFACE, linewidth=2, label=label if i == 0 else None)
            left += v
        ax.text(left + 2, i, "%.1f min" % (left / 60), va="center", color=INK, fontsize=11)
    ax.set_yticks(range(len(names)), names, color=INK, fontsize=11)
    ax.set_xlim(0, 200)
    ax.set_xlabel("Seconds per question, from asking to the answer over SMS (average; estimated)", color=INK2)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.17, 1.03), ncol=4, frameon=False, fontsize=9.5, labelcolor=INK2,
              handlelength=1.2, columnspacing=1.4)
    titled(fig, "A question takes about 2-3 minutes over SMS",
           "Estimated: per-step times measured on 2 real questions over SMS through Twilio (each text ~1 s to send, each back-and-forth\n"
           "~10 s of network and Muse time), applied to each benchmark question's count of texts and back-and-forths.")
    footnote(fig)
    save(fig, "3_time.png")

    # 4. Why: right when a close-up shows the thing clearly
    items = {it["id"]: it for it in run.load("vstar")}
    seen = [(run.seen(items[r["id"]], r), r["score"]) for r in runs["Fixed detail"][0]]
    hit = [s for ok, s in seen if ok]
    miss = [s for ok, s in seen if not ok]
    fig, ax = plt.subplots(figsize=(10, 3.9), facecolor=SURFACE)
    fig.subplots_adjust(left=0.3, right=0.95, top=0.66, bottom=0.12)
    style(ax, grid="x")
    labels = ["A close-up showed it clearly\n(%d of %d questions)" % (len(hit), n), "No close-up showed it clearly\n(%d of %d)" % (len(miss), n)]
    vals = [100 * sum(hit) / max(1, len(hit)), 100 * sum(miss) / max(1, len(miss))]
    ax.barh([1, 0], vals, color=[BLUE, MUTED], height=0.56)
    for y, v in zip([1, 0], vals):
        ax.text(v + 1.5, y, "%.0f%% right" % v, va="center", color=INK, fontsize=11)
    ax.set_yticks([1, 0], labels, color=INK, fontsize=10.5)
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    titled(fig, "When MuZip finds the thing, it is almost always right",
           "Fixed detail (what ships). \"Clearly\" means the thing asked about was at least 16 pixels across in some close-up. Misses are\n"
           "searches that never found it, which is why bigger close-ups help.")
    save(fig, "4_why.png")

    # 5. Cost per point of accuracy above guessing: cost per question / (% right - % guessing gets), in texts, seconds over
    # cell SMS and minutes over satellite. These are multiple choice, so guessing alone is right 1 time in 2 or 4 (39% of
    # these 40); dividing by plain accuracy made a 4 KB photo (25% right, worse than guessing) look cheapest.
    from evac import codes
    sms_of = {}

    def photo_counts(r):  # a whole photo sent as text codes: SMS parts, texts (3 parts each), one round
        b = r.get("bytes", 0)
        if b not in sms_of:
            msg = codes.text(codes.parts("P", b"\0" * max(1, b), "ab"))
            sms_of[b] = (codes.sms_parts(msg), run.texts_of(msg))
        return {"texts": sms_of[b][0], "messages": sms_of[b][1], "rounds": 1, "score": r["score"]}

    def satellite(r):  # each SMS part its own satellite message, ~30 s; each round adds Muse and a reply down
        return r["texts"] * SAT_PER_PART + r["rounds"] * (run.SERVER + SAT_PER_PART)

    rows5 = [("MuZip, " + k.lower(), runs[k][1], runs[k][0]) for k in runs]
    rows5 += [("Photo as WebP, %d KB" % (b // 1000), ORANGE, [photo_counts(r) for r in rs]) for b, rs in webp]
    rows5.append(("Full photo, %.0f KB" % full_kb, MUTED, [photo_counts(r) for r in full]))
    items = {it["id"]: it for it in run.load("vstar")}
    guess = 100 * sum(1 / len(items[i[:-5]]["options"]) for i in ids) / n  # % right by guessing
    cost = []
    for label, colour, rs in rows5:
        acc = 100 * sum(r["score"] for r in rs) / len(rs)
        above = acc - guess
        per_q = (statistics.mean(r["texts"] for r in rs), statistics.mean(map(run.answer_time, rs)), statistics.mean(map(satellite, rs)) / 60)
        if above < 100 / n:  # not even one question better than guessing
            cost.append((label, colour, None, None, None, acc, per_q))
            continue
        cost.append((label, colour, per_q[0] / above, per_q[1] / above, per_q[2] / above, acc, per_q))
    cost.sort(key=lambda c: -(c[2] if c[2] is not None else -1))
    fig, axes = plt.subplots(1, 3, figsize=(12, 6.8), facecolor=SURFACE, sharey=True)
    fig.subplots_adjust(left=0.235, right=0.97, top=0.68, bottom=0.1, wspace=0.18)
    panels = [(2, "Texts per point", "%.1f"), (3, "Seconds per point, cell SMS\n(estimated from 2 real SMS runs)", "%.0f s"),
              (4, "Minutes per point, satellite\n(assumed ~30 s a text, best case)", "%.1f min")]
    for ax, (col, title, fmt) in zip(axes, panels):
        style(ax, grid="x")
        cap = 1.25 * max(c[col] for c in cost if c[col] is not None and not c[0].startswith("Full photo"))
        for i, c in enumerate(cost):
            v = c[col]
            if v is None:
                ax.text(cap * 0.02, i, "no better than guessing", va="center", color=MUTED, fontsize=9.5, style="italic")
                continue
            ax.barh(i, min(v, cap), color=c[1], height=0.6)
            off = v > cap
            ax.text(min(v, cap) + cap * 0.02 if not off else cap * 0.98, i, ("%s >" if off else "%s") % (fmt % v),
                    va="center", ha="right" if off else "left", color=SURFACE if off else INK, fontsize=9.5, weight="bold" if off else None)
        ax.set_xlim(0, cap * 1.18)
        ax.set_title(title, loc="left", color=INK, fontsize=11, pad=8)
    axes[0].set_yticks(range(len(cost)), ["%s  (%.0f%% right)" % (c[0], c[5]) for c in cost], color=INK, fontsize=10)
    fx = next(c for c in cost if c[0] == "MuZip, fixed detail")
    titled(fig, "Cost per point of accuracy above guessing: MuZip is cheapest",
           "Cost per point = cost per question / (%% right - %.0f%%), where %.0f%% is what guessing gets on these multiple-choice questions.\n"
           "Example: fixed detail takes %.0f texts a question and is right %.0f%%, %.0f points above guessing: %.0f / %.0f = %.1f texts per point.\n"
           "Lower is better. The two MuZip bars differ by less than the noise (one more right answer moves fixed detail's by ~13%%);\n"
           "the gap to the compressed photos is real. Photos are counted as if sent as MuZip's text codes."
           % (guess, guess, fx[6][0], fx[5], fx[5] - guess, fx[6][0], fx[5] - guess, fx[2]))
    footnote(fig)
    save(fig, "5_cost_per_accuracy.png")
    for c in cost:
        print("%-28s right %3.0f%%  per point above guessing: texts %s  cell s %s  satellite min %s" % (
            c[0], c[5], *("-" if v is None else "%.1f" % v for v in c[2:5])))
    for k in runs:
        print("%-15s right %3.0f%%  texts %4.0f" % (k, right[k], texts[k]))


if __name__ == "__main__":
    main()
