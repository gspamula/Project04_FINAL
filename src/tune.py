"""Step 2: tune each reader on train -> validation only. The test set is never touched here.

Same budget for every reader: 3 learning rates x 2 seeds = 6 runs, 30 epochs, 224 px input.
(320 px was tried and does not fit in 8 GB for ConvNeXt, so input size is fixed at 224 for all.)
Runs that already finished are skipped, so this can be stopped and restarted safely.

Then picks, for each reader, the learning rate with the best mean validation accuracy over the
two seeds (ties broken by lower mean validation log-loss) and writes results/tuning/selected.json.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from readers import CLASSES, READERS, ROOT

LRS = [1e-4, 3e-4, 1e-3, 3e-3]
SEEDS = [0, 1]
SIZE, EPOCHS = 224, 30
OUT = ROOT / "results/tuning"


def run_dir(reader, lr, seed, out=OUT):
    return out / "runs" / f"{reader}_lr{lr:g}_s{SIZE}_seed{seed}"


def val_logloss(path):
    rows = list(csv.DictReader(open(path)))
    p = np.array([[float(r[f"p_{c}"]) for c in CLASSES] for r in rows])
    y = np.array([CLASSES.index(r["true"]) for r in rows])
    return float(-np.mean(np.log(np.clip(p[np.arange(len(y)), y], 1e-9, 1))))


def main():
    readers = sys.argv[1:] or READERS
    for reader in readers:
        for lr in LRS:
            for seed in SEEDS:
                if (run_dir(reader, lr, seed) / "summary.json").exists():
                    continue
                subprocess.run([sys.executable, str(ROOT / "src/train_reader.py"), "--reader", reader, "--lr", str(lr),
                                "--size", str(SIZE), "--epochs", str(EPOCHS), "--seed", str(seed), "--eval", "val",
                                "--out", "results/tuning/runs"], check=True)

    select()


def select(out=OUT):
    """Pick each reader's learning rate from validation results only. Returns (table, selected)."""
    table, selected = [], {}
    for reader in READERS:
        best = None
        for lr in LRS:
            runs = [run_dir(reader, lr, s, out) for s in SEEDS]
            if not all((r / "summary.json").exists() for r in runs):
                continue
            accs = [json.load(open(r / "summary.json"))["val_accuracy"] for r in runs]
            lls = [val_logloss(r / "predictions_val.csv") for r in runs]
            row = dict(reader=reader, lr=lr, val_acc_mean=round(float(np.mean(accs)), 4),
                       val_acc_seeds=accs, val_logloss_mean=round(float(np.mean(lls)), 4))
            table.append(row)
            key = (row["val_acc_mean"], -row["val_logloss_mean"])
            if best is None or key > best[0]:
                best = (key, lr)
        if best:
            selected[reader] = dict(lr=best[1], size=SIZE, epochs=EPOCHS)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "tuning_table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["reader", "lr", "val_acc_mean", "val_acc_seeds", "val_logloss_mean"])
        w.writeheader(); w.writerows(table)
    json.dump(selected, open(out / "selected.json", "w"), indent=1)
    for r in table:
        print(r)
    print("selected:", selected)
    return table, selected


if __name__ == "__main__":
    main()
