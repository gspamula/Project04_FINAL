"""Second step: correct a reader's labels with gorintō order, using A* search.

On a gorintō (and the sotoba / pillars that copy it) the five seed syllables run top to
bottom KHA, HA, RA, VA, A. A reader looks at one crop at a time and never sees that order.
This step looks at a whole column at once:

1. Group the human boxes of one photo into columns by position only (never by label):
   two boxes link when their centres are within X_TOL box widths sideways and the vertical
   gap is at most Y_GAP box heights. Fixed from the training split's layout (97% of
   neighbouring pairs in such columns follow the order), not tuned.
2. For each column (top to bottom) find the labelling with the lowest cost
       cost = sum over boxes of -log p(label)           (how surprised the reader is)
            + LAMBDA x number of neighbouring pairs that break the order.
   LAMBDA = 0 gives back the reader's own answers. A large LAMBDA forces the order.
   The search is A*: a state is (how many boxes labelled, last label); g = cost so far;
   h = sum of each remaining box's cheapest -log p. h never overestimates (the order
   penalty is >= 0), so the first finished path A* pops is the cheapest one.
3. LAMBDA is chosen on validation (5 final seeds, val predictions). Ties go to the
   larger LAMBDA (the one that tests the order idea most strongly). Rule fixed before
   running.

Usage:
    python src/order.py val    # choose LAMBDA on validation, writes results/order/selected_order.json
    python src/order.py test   # one evaluation on test with the chosen LAMBDA (refuses without val)
"""
import csv
import heapq
import itertools
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from readers import CLASSES, READERS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/order"
FINAL = ROOT / "results/final"
ORDER = ["KHA", "HA", "RA", "VA", "A"]          # top to bottom
RANK = {f: i for i, f in enumerate(ORDER)}
X_TOL, Y_GAP = 0.5, 2.0
LAMBDAS = [0.0, 0.5, 1.0, 2.0, 4.0, 1e6]          # 1e6 = "always obey the order where possible"
B = 10_000
EPS = 1e-6


# ---------- 1. columns from box positions only ----------
def columns(items, x_tol=X_TOL, y_gap=Y_GAP):
    """items: dicts with 'box' (x0, y0, x1, y1). Returns lists of items, each sorted top->bottom.
    Chain linking with union-find (adapted from Project_2_ML scripts/gorinto.py, minus its
    label-based face split, which would use the answers)."""
    n = len(items)
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            a, b = items[i]["box"], items[j]["box"]
            w = max(a[2] - a[0], b[2] - b[0])
            h = max(a[3] - a[1], b[3] - b[1])
            gap = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
            if abs((a[0] + a[2]) / 2 - (b[0] + b[2]) / 2) <= x_tol * w and gap <= y_gap * h:
                par[find(i)] = find(j)
    groups = defaultdict(list)
    for i in range(n):
        groups[find(i)].append(items[i])
    return [sorted(g, key=lambda d: (d["box"][1] + d["box"][3]) / 2) for g in groups.values()]


# ---------- 2. A* search over one column ----------
def step_cost(prev_rank, rank, lam):
    return lam if prev_rank is not None and rank <= prev_rank else 0.0


def astar(probs, lam):
    """probs: list (top->bottom) of dicts family -> probability. Returns (labels, cost, expanded)."""
    n = len(probs)
    nll = [{f: -math.log(max(p[f], EPS)) for f in ORDER} for p in probs]
    best_rest = [0.0] * (n + 1)                       # h: cheapest possible rest, ignoring order
    for i in range(n - 1, -1, -1):
        best_rest[i] = best_rest[i + 1] + min(nll[i].values())
    tie = itertools.count()
    heap = [(best_rest[0], next(tie), 0.0, 0, None, ())]  # f, tie, g, i, last rank, labels
    seen = {}
    expanded = 0
    while heap:
        f, _, g, i, last, labels = heapq.heappop(heap)
        if i == n:
            return list(labels), g, expanded
        if seen.get((i, last), math.inf) <= g:
            continue
        seen[(i, last)] = g
        expanded += 1
        for fam in ORDER:
            r = RANK[fam]
            g2 = g + nll[i][fam] + step_cost(last, r, lam)
            heapq.heappush(heap, (g2 + best_rest[i + 1], next(tie), g2, i + 1, r, labels + (fam,)))
    raise RuntimeError("unreachable")


def brute(probs, lam):
    """Try every labelling (5^n). Only for checking astar on short columns."""
    best = None
    for labels in itertools.product(ORDER, repeat=len(probs)):
        c, last = 0.0, None
        for p, fam in zip(probs, labels):
            c += -math.log(max(p[fam], EPS)) + step_cost(last, RANK[fam], lam)
            last = RANK[fam]
        if best is None or c < best[1] - 1e-12:
            best = (list(labels), c)
    return best


# ---------- applying it to a reader's predictions ----------
def load_boxes():
    return {r["crop_id"]: r for r in csv.DictReader(open(ROOT / "data/crops/crops.csv"))
            if r["box_source"] == "gt"}


def correct_preds(pred_rows, boxes, lam):
    """pred_rows: rows of predictions_<split>.csv. Returns {crop_id: new label}."""
    by_photo = defaultdict(list)
    for r in pred_rows:
        b = boxes[r["crop_id"]]
        by_photo[r["file_name"]].append(dict(
            crop_id=r["crop_id"], box=[float(b[k]) for k in ("x0", "y0", "x1", "y1")],
            probs={f: float(r[f"p_{f}"]) for f in CLASSES}))
    out = {}
    for items in by_photo.values():
        for col in columns(items):
            labels, _, _ = astar([d["probs"] for d in col], lam)
            for d, fam in zip(col, labels):
                out[d["crop_id"]] = fam
    return out


def selected_runs(reader):
    sel = json.load(open(ROOT / "results/tuning/selected.json"))[reader]
    runs = sorted(FINAL.glob(f"runs/{reader}_lr{sel['lr']:g}_s{sel['size']}_seed*"))
    return [r for r in runs if (r / "summary.json").exists()]


def per_crop(reader, split, lam, boxes):
    """{crop_id: fraction of seeds correct}, list of per-seed accuracies, n labels changed."""
    hits, accs, changed = defaultdict(list), [], 0
    for run in selected_runs(reader):
        rows = list(csv.DictReader(open(run / f"predictions_{split}.csv")))
        new = correct_preds(rows, boxes, lam)
        ok = [new[r["crop_id"]] == r["true"] for r in rows]
        changed += sum(new[r["crop_id"]] != r["pred"] for r in rows)
        accs.append(float(np.mean(ok)))
        for r, o in zip(rows, ok):
            hits[r["crop_id"]].append(o)
    return {k: float(np.mean(v)) for k, v in hits.items()}, accs, changed


def column_stats(split, boxes):
    rows = [r for r in boxes.values() if r["split"] == split]
    by_photo = defaultdict(list)
    for r in rows:
        by_photo[r["file_name"]].append(dict(box=[float(r[k]) for k in ("x0", "y0", "x1", "y1")]))
    cols = [c for items in by_photo.values() for c in columns(items)]
    multi = [c for c in cols if len(c) > 1]
    return dict(crops=len(rows), columns=len(cols), columns_2plus=len(multi),
                crops_in_columns_2plus=sum(len(c) for c in multi))


def lam_name(lam):
    return "hard" if lam >= 1e5 else f"{lam:g}"


# ---------- 3a. choose LAMBDA on validation ----------
def run_val():
    OUT.mkdir(parents=True, exist_ok=True)
    boxes = load_boxes()
    table, chosen = [], {}
    for reader in READERS:
        scores = []
        for lam in LAMBDAS:
            _, accs, changed = per_crop(reader, "val", lam, boxes)
            scores.append((float(np.mean(accs)), lam))
            table.append(dict(reader=reader, lam=lam_name(lam), val_acc=round(float(np.mean(accs)), 4),
                              val_acc_seeds=" ".join(f"{a:.4f}" for a in accs), labels_changed=changed))
            print(table[-1])
        best = max(s for s, _ in scores)
        chosen[reader] = max(lam for s, lam in scores if abs(s - best) < 1e-9)   # tie -> larger LAMBDA
    with open(OUT / "val_table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(table[0]))
        w.writeheader(); w.writerows(table)
    json.dump(dict(lam=chosen, x_tol=X_TOL, y_gap=Y_GAP, lambdas=LAMBDAS,
                   val_columns=column_stats("val", boxes)), open(OUT / "selected_order.json", "w"), indent=1)
    print("selected:", {r: lam_name(l) for r, l in chosen.items()})


# ---------- 3b. one evaluation on test ----------
def boot_diff(alone, ordered, rows, rng):
    by_obj = defaultdict(list)
    for r in rows:
        by_obj[r["object_id"]].append(r["crop_id"])
    objs = sorted(by_obj)
    d = np.empty(B)
    for b in range(B):
        cids = [c for i in rng.choice(len(objs), len(objs), replace=True) for c in by_obj[objs[i]]]
        d[b] = np.mean([ordered[c] for c in cids]) - np.mean([alone[c] for c in cids])
    return d


def run_test():
    sel_path = OUT / "selected_order.json"
    if not sel_path.exists():
        sys.exit("run `python src/order.py val` first: LAMBDA must be chosen on validation")
    sel = json.load(open(sel_path))
    boxes = load_boxes()
    rng = np.random.default_rng(0)
    main_rows, sens = [], []
    for reader in READERS:
        lam = sel["lam"][reader]
        rows = list(csv.DictReader(open(selected_runs(reader)[0] / "predictions_test.csv")))
        alone, accs0, _ = per_crop(reader, "test", 0.0, boxes)
        ordered, accs1, changed = per_crop(reader, "test", lam, boxes)
        d = boot_diff(alone, ordered, rows, rng)
        per_class = {}
        for k in CLASSES:
            ids = [r["crop_id"] for r in rows if r["true"] == k]
            per_class[f"{k}_alone"] = round(float(np.mean([alone[c] for c in ids])), 4)
            per_class[f"{k}_order"] = round(float(np.mean([ordered[c] for c in ids])), 4)
        main_rows.append(dict(reader=reader, lam=lam_name(lam),
                              acc_alone=round(float(np.mean(accs0)), 4), acc_order=round(float(np.mean(accs1)), 4),
                              diff=round(float(np.mean(accs1) - np.mean(accs0)), 4),
                              diff_ci95_low=round(float(np.percentile(d, 2.5)), 4),
                              diff_ci95_high=round(float(np.percentile(d, 97.5)), 4),
                              share_draws_le_0=round(float(np.mean(d <= 0)), 4),
                              labels_changed_5_seeds=changed, **per_class))
        print(main_rows[-1])
        for l2 in LAMBDAS:        # sensitivity only; the headline uses the LAMBDA chosen on val
            _, a, c = per_crop(reader, "test", l2, boxes)
            sens.append(dict(reader=reader, lam=lam_name(l2), test_acc=round(float(np.mean(a)), 4),
                             labels_changed=c, chosen_on_val=(l2 == lam)))
    for name, rows_ in (("test_table.csv", main_rows), ("test_sensitivity.csv", sens)):
        with open(OUT / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows_[0]))
            w.writeheader(); w.writerows(rows_)
    json.dump(dict(selected=sel, test_columns=column_stats("test", boxes), results=main_rows),
              open(OUT / "test_summary.json", "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("val", "test"):
        sys.exit(__doc__)
    run_val() if sys.argv[1] == "val" else run_test()
