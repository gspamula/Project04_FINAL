"""Train ONE reader once and save its predictions.

Example:
  python src/train_reader.py --reader convnext_t --lr 3e-4 --size 224 --seed 0 --eval val
  python src/train_reader.py --reader convnext_t --lr 3e-4 --size 224 --seed 0 --eval val test   # final runs only

The loop is identical for every reader:
  - fine-tune ALL layers, AdamW, cosine learning-rate decay with 2 warm-up epochs,
    label smoothing 0.1, fixed number of epochs (no early stopping, no picking the best epoch)
  - augmentation that keeps the character's identity: small random crop/zoom, small tilt (+-10 deg),
    brightness/contrast/saturation jitter, occasional blur. NO mirror flips (a mirrored bonji is
    not the same character).
Writes results/runs/<run_name>/{summary.json, predictions_<split>.csv}.
"""
import argparse
import csv
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torchvision.transforms as T

from readers import CLASSES, ROOT, build, load_rows, n_params


def transforms(size, mean, std, train):
    norm = [T.ToTensor(), T.Normalize(mean, std)]
    if not train:
        return T.Compose([T.Resize((size, size)), *norm])
    return T.Compose([
        T.RandomResizedCrop(size, scale=(0.75, 1.0), ratio=(0.9, 1.1)),
        T.RandomRotation(10, fill=128),
        T.ColorJitter(0.3, 0.3, 0.2, 0.02),
        T.RandomApply([T.GaussianBlur(5, sigma=(0.1, 1.5))], p=0.2),
        *norm])


class Crops(torch.utils.data.Dataset):
    def __init__(self, rows, tf):
        self.rows, self.tf = rows, tf

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        return self.tf(r["image"]), r["label"]


def seed_all(seed):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)


@torch.no_grad()
def predict(model, rows, tf, device, batch=32):
    model.eval()
    probs = []
    for i in range(0, len(rows), batch):
        x = torch.stack([tf(r["image"]) for r in rows[i:i + batch]]).to(device)
        probs.append(model(x).float().softmax(1).cpu())
    return torch.cat(probs).numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reader", required=True)
    ap.add_argument("--lr", type=float, required=True)
    ap.add_argument("--size", type=int, default=224)
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--eval", nargs="+", default=["val"], help="splits to predict after training (test only in final runs)")
    ap.add_argument("--out", default="results/runs")
    ap.add_argument("--device", default="auto", help="auto (Apple GPU if available), mps or cpu")
    ap.add_argument("--limit", type=int, default=0, help="smoke tests only: use the first N training crops")
    a = ap.parse_args()

    device = ("mps" if torch.backends.mps.is_available() else "cpu") if a.device == "auto" else a.device
    seed_all(a.seed)
    name = f"{a.reader}_lr{a.lr:g}_s{a.size}_seed{a.seed}"
    out = ROOT / a.out / name
    out.mkdir(parents=True, exist_ok=True)

    model, mean, std = build(a.reader)
    model.to(device)
    train_rows = load_rows("train")
    if a.limit:
        train_rows = train_rows[:a.limit]
    dl = torch.utils.data.DataLoader(Crops(train_rows, transforms(a.size, mean, std, True)),
                                     batch_size=a.batch, shuffle=True, num_workers=0,
                                     generator=torch.Generator().manual_seed(a.seed))
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.05)
    steps = a.epochs * len(dl)
    warm = 2 * len(dl)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + np.cos(np.pi * (s - warm) / max(1, steps - warm))))
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.1)

    t0, history = time.time(), []
    for ep in range(a.epochs):
        model.train()
        tot, n = 0.0, 0
        for x, y in dl:
            x, y = x.to(device), y.to(device)
            loss = loss_fn(model(x), y)
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
            tot += loss.item() * len(y); n += len(y)
        history.append(round(tot / n, 4))
        print(f"{name} epoch {ep + 1}/{a.epochs} loss {tot / n:.4f} ({time.time() - t0:.0f}s)", flush=True)

    summary = dict(run=name, reader=a.reader, lr=a.lr, size=a.size, epochs=a.epochs, batch=a.batch, seed=a.seed,
                   params=n_params(model), device=device, train_seconds=round(time.time() - t0, 1),
                   train_loss=history, torch=torch.__version__)
    eval_tf = transforms(a.size, mean, std, False)
    for split in a.eval:
        rows = load_rows(split)
        p = predict(model, rows, eval_tf, device)
        pred = p.argmax(1)
        acc = float(np.mean([pr == r["label"] for pr, r in zip(pred, rows)]))
        summary[f"{split}_accuracy"] = round(acc, 4)
        summary[f"{split}_n"] = len(rows)
        with open(out / f"predictions_{split}.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["crop_id", "file_name", "object_id", "box_px", "true", "pred", *[f"p_{c}" for c in CLASSES]])
            for r, pr, pp in zip(rows, pred, p):
                w.writerow([r["crop_id"], r["file_name"], r["object_id"], r["box_px"], r["family"], CLASSES[pr],
                            *[f"{v:.5f}" for v in pp]])
        print(f"{name} {split} accuracy {acc:.3f} (n={len(rows)})")
    json.dump(summary, open(out / "summary.json", "w"), indent=1)


if __name__ == "__main__":
    main()
