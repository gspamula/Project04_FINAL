"""Live demo for the presentation: the gorintō order step fixing real columns.

Uses ConvNeXt-Tiny's saved validation predictions (seed 0) and the human boxes' positions.
Validation only: the test set is never read. Prints, for each column the order step changed,
the reader's answer, the A* answer and the true labels, then the validation accuracy over all
5 seeds with and without the order.

Run:  .venv/bin/python src/demo_order.py      (PyCharm: "6 Demo: A* on validation columns")
"""
import csv
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from order import CLASSES, astar, columns, load_boxes, per_crop, selected_runs  # noqa: E402

READER, HARD, PAUSE = "convnext_t", 1e6, 3.0
CLEAR = "\033[2J\033[H"           # one column per screen, so each fits in the Run panel


def row(name, labels, truth=None):
    cells = "  ".join(f"{f:<3}" for f in labels)
    if truth is None:
        return f"  {name:<14}{cells}"
    wrong = sum(a != b for a, b in zip(labels, truth))
    return f"  {name:<14}{cells}    {'all right' if wrong == 0 else f'{wrong} wrong'}"


def main():
    boxes = load_boxes()
    run = selected_runs(READER)[0]
    preds = list(csv.DictReader(open(run / "predictions_val.csv")))
    by_photo = defaultdict(list)
    for r in preds:
        b = boxes[r["crop_id"]]
        by_photo[r["file_name"]].append(dict(
            box=[float(b[k]) for k in ("x0", "y0", "x1", "y1")], pred=r["pred"], true=r["true"],
            probs={f: float(r[f"p_{f}"]) for f in CLASSES}))

    print(CLEAR + "Reader: ConvNeXt-Tiny, validation set only.")
    print("Showing every column where the gorintō order changed the reader's answer.", flush=True)
    time.sleep(PAUSE)
    shown = 0
    for items in by_photo.values():
        for col in columns(items):
            alone = [d["pred"] for d in col]
            fixed, cost, expanded = astar([d["probs"] for d in col], HARD)
            if fixed == alone:
                continue
            shown += 1
            truth = [d["true"] for d in col]
            print(CLEAR + f"Column {shown}: {len(col)} boxes, top to bottom. A* checked {expanded} states"
                  f" instead of all {5 ** len(col):,} labellings")
            print(row("reader alone", alone, truth))
            print(row("with A*", fixed, truth))
            print(row("true", truth), flush=True)
            time.sleep(PAUSE)

    _, alone_acc, _ = per_crop(READER, "val", 0.0, boxes)
    _, order_acc, _ = per_crop(READER, "val", HARD, boxes)
    print(CLEAR + "Validation accuracy, mean of 5 seeds:")
    print(f"  reader alone     {np.mean(alone_acc):.1%}")
    print(f"  with the order   {np.mean(order_acc):.1%}", flush=True)


if __name__ == "__main__":
    main()
