"""Step 4: score the final runs (5 seeds per reader) on the held-out test crops.

Reports, per reader:
  - accuracy (mean and spread over seeds), per-class accuracy, macro accuracy
  - 95% intervals from resampling whole MONUMENTS (10,000 draws), and paired differences
  - accuracy by character size (same bins as the SPIE poster)
  - accuracy on the 80 bonji the SPIE detector found vs the 67 it missed
  - confusion matrix
Baselines: chance (20%) and always guessing the most common training class.
Reference: the SPIE YOLO detector read 72 of the 80 it found.
Writes results/final/{summary.json, readers_table.csv, by_size.csv, by_detector.csv} and figures.
"""
import csv
import json
from collections import Counter, defaultdict

import numpy as np

from readers import CLASSES, READERS, ROOT

FINAL = ROOT / "results/final"
NAMES = {"yolo26n_cls": "YOLO26n-cls (baseline)", "resnet50": "ResNet-50",
         "convnext_t": "ConvNeXt-Tiny (1k)", "convnext_t22k": "ConvNeXt-Tiny (22k)"}
SIZE_BINS = [(0, 100, "<100 px"), (100, 200, "100–200 px"), (200, 400, "200–400 px"), (400, 1e9, ">400 px")]
PAIRS = [("resnet50", "yolo26n_cls"), ("convnext_t", "yolo26n_cls"), ("convnext_t", "resnet50"),
         ("convnext_t22k", "convnext_t")]
B = 10_000


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u else 0


def detector_found():
    """crop_id of each test bonji that the frozen SPIE 1024 px detector found (IoU >= 0.5, score >= 0.25,
    one-to-one by score, the same rule as make_crops.py and the SPIE evaluation)."""
    rows = list(csv.DictReader(open(ROOT / "data/crops/crops.csv")))
    gt = defaultdict(list); det = defaultdict(list)
    for r in rows:
        if r["split"] != "test":
            continue
        box = tuple(float(r[k]) for k in ("x0", "y0", "x1", "y1"))
        (gt if r["box_source"] == "gt" else det)[r["file_name"]].append((r, box))
    found, read_right = set(), set()
    for f, dets in det.items():
        used = set()
        for r, b in sorted(dets, key=lambda d: -float(d[0]["yolo_score"])):
            cands = [(iou(b, g[1]), g[0]["crop_id"], g[0]["family"]) for g in gt[f] if g[0]["crop_id"] not in used]
            best = max(cands, default=(0, None, None))
            if best[0] >= 0.5:
                used.add(best[1]); found.add(best[1])
                if r["yolo_family"] == best[2]:
                    read_right.add(best[1])
    return found, read_right


def load_final(final, sel_path):
    """correct[reader] -> {crop_id: fraction of seeds correct}; preds for confusion; meta per crop."""
    sel = json.load(open(sel_path))
    correct, conf, meta, seeds_acc, params = {}, {}, {}, {}, {}
    for reader in READERS:
        s = sel[reader]
        runs = sorted((final / "runs").glob(f"{reader}_lr{s['lr']:g}_s{s['size']}_seed*"))
        runs = [r for r in runs if (r / "summary.json").exists()]
        per = defaultdict(list); cm = np.zeros((5, 5), int); accs = []
        for r in runs:
            summ = json.load(open(r / "summary.json"))
            accs.append(summ["test_accuracy"]); params[reader] = summ["params"]
            for row in csv.DictReader(open(r / "predictions_test.csv")):
                per[row["crop_id"]].append(row["pred"] == row["true"])
                cm[CLASSES.index(row["true"]), CLASSES.index(row["pred"])] += 1
                meta[row["crop_id"]] = row
        correct[reader] = {k: float(np.mean(v)) for k, v in per.items()}
        conf[reader] = cm; seeds_acc[reader] = accs
    return correct, conf, meta, seeds_acc, params, sel


def boot(correct, meta, rng):
    """Monument-level bootstrap: returns per-draw accuracy for each reader (paired across readers)."""
    by_obj = defaultdict(list)
    for cid, m in meta.items():
        by_obj[m["object_id"]].append(cid)
    objs = sorted(by_obj)
    draws = {r: np.empty(B) for r in correct}
    for b in range(B):
        pick = rng.choice(len(objs), len(objs), replace=True)
        cids = [c for i in pick for c in by_obj[objs[i]]]
        for r in correct:
            draws[r][b] = np.mean([correct[r][c] for c in cids])
    return draws


def main(final=FINAL, sel_path=ROOT / "results/tuning/selected.json", make_figures=True):
    rng = np.random.default_rng(0)
    correct, conf, meta, seeds_acc, params, sel = load_final(final, sel_path)
    found, yolo_read_right = detector_found()
    crops = list(meta)
    train_counts = Counter(r["family"] for r in csv.DictReader(open(ROOT / "data/crops/crops.csv"))
                           if r["split"] == "train" and r["box_source"] == "gt")
    majority = train_counts.most_common(1)[0][0]
    majority_acc = np.mean([meta[c]["true"] == majority for c in crops])
    draws = boot(correct, meta, rng)

    table = []
    for r in READERS:
        acc = np.mean([correct[r][c] for c in crops])
        per_class = {k: round(float(np.mean([correct[r][c] for c in crops if meta[c]["true"] == k])), 4) for k in CLASSES}
        table.append(dict(
            reader=NAMES[r], params_M=round(params[r] / 1e6, 1), lr=sel[r]["lr"],
            test_acc=round(float(acc), 4), seed_sd=round(float(np.std(seeds_acc[r], ddof=1)), 4),
            seed_min=min(seeds_acc[r]), seed_max=max(seeds_acc[r]), n_seeds=len(seeds_acc[r]),
            ci95_low=round(float(np.percentile(draws[r], 2.5)), 4), ci95_high=round(float(np.percentile(draws[r], 97.5)), 4),
            macro_acc=round(float(np.mean(list(per_class.values()))), 4),
            **{f"acc_{k}": v for k, v in per_class.items()},
            acc_detector_found=round(float(np.mean([correct[r][c] for c in crops if c in found])), 4),
            acc_detector_missed=round(float(np.mean([correct[r][c] for c in crops if c not in found])), 4)))
    diffs = []
    for a, b in PAIRS:
        d = draws[a] - draws[b]
        obs = np.mean([correct[a][c] for c in crops]) - np.mean([correct[b][c] for c in crops])
        diffs.append(dict(comparison=f"{NAMES[a]} minus {NAMES[b]}", observed=round(float(obs), 4),
                          ci95_low=round(float(np.percentile(d, 2.5)), 4), ci95_high=round(float(np.percentile(d, 97.5)), 4),
                          share_of_draws_le_0=round(float(np.mean(d <= 0)), 4)))
    by_size = []
    for lo, hi, lab in SIZE_BINS:
        ids = [c for c in crops if lo <= float(meta[c]["box_px"]) < hi]
        by_size.append(dict(size=lab, n=len(ids), **{NAMES[r]: round(float(np.mean([correct[r][c] for c in ids])), 4) if ids else ""
                                                     for r in READERS}))
    by_det = [dict(subset="found by SPIE detector", n=len([c for c in crops if c in found]),
                   spie_detector_own_reading=round(len(yolo_read_right) / max(1, len(found)), 4),
                   **{NAMES[r]: next(t for t in table if t["reader"] == NAMES[r])["acc_detector_found"] for r in READERS}),
              dict(subset="missed by SPIE detector", n=len([c for c in crops if c not in found]),
                   spie_detector_own_reading="",
                   **{NAMES[r]: next(t for t in table if t["reader"] == NAMES[r])["acc_detector_missed"] for r in READERS})]

    def write(name, rows):
        with open(final / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    write("readers_table.csv", table); write("differences.csv", diffs)
    write("by_size.csv", by_size); write("by_detector.csv", by_det)
    summary = dict(n_test=len(crops), n_monuments=len({meta[c]["object_id"] for c in crops}),
                   chance=0.2, majority_class=majority, majority_acc=round(float(majority_acc), 4),
                   spie_detector=dict(found=len(found), read_right=len(yolo_read_right)),
                   readers=table, differences=diffs, by_size=by_size, by_detector=by_det,
                   confusion={NAMES[r]: conf[r].tolist() for r in READERS}, classes=CLASSES)
    json.dump(summary, open(final / "summary.json", "w"), indent=1)
    if make_figures:
        figures(summary, final)
    for t in table:
        print(t)
    for d in diffs:
        print(d)
    return summary


def figures(s, final=FINAL):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False})
    cols = ["#9a9a9a", "#1f77b4", "#d62728", "#e377c2"]
    t = s["readers"]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(t))
    ax.bar(x, [r["test_acc"] for r in t], color=cols,
           yerr=[[r["test_acc"] - r["ci95_low"] for r in t], [r["ci95_high"] - r["test_acc"] for r in t]], capsize=6)
    for i, r in enumerate(t):
        ax.text(i, r["ci95_high"] + 0.02, f"{r['test_acc']:.0%}", ha="center")
    ax.axhline(0.2, ls="--", c="k", lw=1); ax.text(len(t) - 0.5, 0.21, "chance", ha="right", fontsize=10)
    ax.set_xticks(x, [f"{r['reader']}\n{r['params_M']} M" for r in t], fontsize=10)
    ax.set_ylim(0, 1.1); ax.set_ylabel(f"test accuracy (n={s['n_test']})")
    ax.set_title("Identifying the five bonji from human-cut crops (95% interval: resampled monuments)", fontsize=11)
    fig.tight_layout(); fig.savefig(final / "fig_accuracy.png", dpi=200)

    fig, axs = plt.subplots(1, 4, figsize=(16, 4))
    for ax, (name, cm) in zip(axs, s["confusion"].items()):
        cm = np.array(cm); norm = cm / cm.sum(1, keepdims=True)
        ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
        for i in range(5):
            for j in range(5):
                ax.text(j, i, f"{norm[i, j]:.0%}", ha="center", va="center", fontsize=9,
                        color="white" if norm[i, j] > 0.5 else "black")
        ax.set_xticks(range(5), CLASSES); ax.set_yticks(range(5), CLASSES)
        ax.set_title(name, fontsize=11); ax.set_xlabel("predicted")
    axs[0].set_ylabel("true")
    fig.tight_layout(); fig.savefig(final / "fig_confusion.png", dpi=200)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bins = s["by_size"]; w = 0.2
    for i, (r, c) in enumerate(zip(t, cols)):
        ax.bar(np.arange(len(bins)) + (i - 1.5) * w, [b[r["reader"]] or 0 for b in bins], w, color=c, label=r["reader"])
    ax.set_xticks(range(len(bins)), [f"{b['size']}\n(n={b['n']})" for b in bins])
    ax.set_ylim(0, 1.05); ax.set_ylabel("test accuracy"); ax.legend(fontsize=9, frameon=False)
    ax.set_title("Accuracy by character size in the original photo", fontsize=11)
    fig.tight_layout(); fig.savefig(final / "fig_by_size.png", dpi=200)


if __name__ == "__main__":
    main()
