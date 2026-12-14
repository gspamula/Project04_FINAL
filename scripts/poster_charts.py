"""Redraw the two test-set charts at poster scale (fonts readable from ~2 m).
Numbers come from bodis_five_class/results/test/final_reviewed/test_summary.json
and results/report/test_recall_by_size.csv (Project02_ML_workspace)."""
import json, csv, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

SRC = Path(sys.argv[1]); OUT = Path(sys.argv[2])
S = json.load(open(SRC / "test/final_reviewed/test_summary.json"))
runs = [("640_plain", "640 px", "#2a78d6"), ("1024_plain", "1024 px", "#eb6834"),
        ("1024_improved", "1024 px + tiles", "#1baf7a"), ("1024w_plain", "1024 px + fake weathering", "#eda200")]
plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 20, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#6b6257"})

def bars(ax, groups, series, ylabel):
    n = len(series); w = 0.8 / n
    for i, (lab, col, vals) in enumerate(series):
        xs = [g + (i - (n - 1) / 2) * w for g in range(len(groups))]
        ax.bar(xs, vals, w * 0.92, color=col, label=lab)
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.015, f"{v:.0%}", ha="center", va="bottom", fontsize=17)
    ax.set_xticks(range(len(groups)), groups); ax.set_ylim(0, 1.08)
    ax.set_yticks([0, .25, .5, .75, 1], ["0", "25%", "50%", "75%", "100%"])
    ax.yaxis.grid(True, color="#e6dfd2"); ax.set_axisbelow(True); ax.set_ylabel(ylabel)

fig, ax = plt.subplots(figsize=(10.6, 5.4))
keys = [("precision", "Precision"), ("recall", "Recall"), ("family_accuracy_on_found", "Right family\nwhen found")]
bars(ax, [k[1] for k in keys], [(lab, col, [S[r][k] for k, _ in keys]) for r, lab, col in runs], "")
ax.legend(ncol=2, frameon=False, fontsize=17, loc="upper left", bbox_to_anchor=(0, 1.13))
fig.tight_layout(); fig.savefig(OUT / "chart_test_bars.png", dpi=200, transparent=True)

rows = list(csv.DictReader(open(SRC / "report/test_recall_by_size.csv")))
bins = list(dict.fromkeys(r["bin"] for r in rows)); n = {r["bin"]: r["n"] for r in rows}
cfgs = [("640 px", "#2a78d6"), ("1024 px", "#eb6834"), ("1024 px + tiles", "#1baf7a")]
fig, ax = plt.subplots(figsize=(10.6, 5.0))
bars(ax, [f"{b}\n(n={n[b]})" for b in bins],
     [(c, col, [float(next(r["recall"] for r in rows if r["config"] == c and r["bin"] == b)) for b in bins]) for c, col in cfgs],
     "found and read right")
ax.legend(frameon=False, fontsize=17, loc="upper right")
ax.set_xlabel("character size in the original photo (longest side)", labelpad=8)
fig.tight_layout(); fig.savefig(OUT / "chart_size_recall.png", dpi=200, transparent=True)
print("ok")
