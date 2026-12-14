"""Cut one image per bonji from the existing labelled boxes (no new annotation).

Outputs data/crops/<split>/<crop_id>.png and data/crops/crops.csv.

Splits (unchanged from the frozen five-family experiment, split by physical monument):
  train / val : bodis_five_class split_manifest.csv  (N0.5 Zentsūji + 2025 Gokokuji task incl. V0.1)
  test        : 21 held-out photos, reviewed ground truth (Okunoin + Shibuya)
Two kinds of boxes:
  gt   : the human box (the "perfect finder")
  yolo : the frozen 1024 px YOLO26n box (the real finder), test and val only

Each crop keeps the full phone resolution, plus a margin of MARGIN x the box size on every
side, then is padded to a square with the mean edge colour so the character is not stretched.
"""
import csv
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CFG = json.load(open(ROOT / "config/paths.json"))
FC = Path(CFG["five_class_root"])
OUT = ROOT / "data/crops"
MARGIN = 0.10
MAX_SIDE = 512          # longer side cap for storage; readers resize again anyway
FAM = {"a": "A", "va": "VA", "ra": "RA", "ha": "HA", "kha": "KHA"}


def load_photo(path, ann_w, ann_h):
    im = Image.open(path)
    if im.size != (ann_w, ann_h):          # annotation coordinates are in the upright image
        im = ImageOps.exif_transpose(im)
    assert im.size == (ann_w, ann_h), (path, im.size, ann_w, ann_h)
    return im.convert("RGB")


def square_crop(im, x0, y0, x1, y1):
    w, h = x1 - x0, y1 - y0
    side = max(w, h) * (1 + 2 * MARGIN)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box = [round(cx - side / 2), round(cy - side / 2), round(cx + side / 2), round(cy + side / 2)]
    W, H = im.size
    inner = (max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3]))
    patch = im.crop(inner)
    edge = ImageOps.fit(patch, (1, 1)).getpixel((0, 0))          # mean colour for padding
    canvas = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), edge)
    canvas.paste(patch, (inner[0] - box[0], inner[1] - box[1]))
    if max(canvas.size) > MAX_SIDE:
        canvas = canvas.resize((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    return canvas, max(w, h)


def main():
    rows = []
    images = {r["image_key"]: r for r in csv.DictReader(open(FC / CFG["images"]))}
    split_of = {r["file_name"]: (r["split"], r["object_id"]) for r in csv.DictReader(open(FC / CFG["split_manifest"]))}

    # ---- train / val: human boxes -------------------------------------------------------
    by_img = {}
    for a in csv.DictReader(open(FC / CFG["annotations"])):
        if a["role"] == "target":
            by_img.setdefault(a["image_key"], []).append(a)
    for key, anns in by_img.items():
        meta = images[key]
        split, obj = split_of[meta["file_name"]]
        im = load_photo(meta["path"], int(meta["ann_width"]), int(meta["ann_height"]))
        for a in anns:
            x, y, w, h = (float(a[k]) for k in ("x", "y", "w", "h"))
            crop, size = square_crop(im, x, y, x + w, y + h)
            cid = f"{split}_gt_{a['ann_id'].replace(':', '-')}"
            (OUT / split).mkdir(parents=True, exist_ok=True)
            crop.save(OUT / split / f"{cid}.png")
            rows.append(dict(crop_id=cid, split=split, box_source="gt", file_name=meta["file_name"], object_id=obj,
                             family=a["family"], box_px=round(size, 1), x0=x, y0=y, x1=x + w, y1=y + h,
                             yolo_family="", yolo_score="", matched_gt=""))

    # ---- val: YOLO boxes (frozen 1024 px model; events already matched to ground truth) ----
    val_paths = {m["file_name"]: m for m in images.values()}
    ev = [e for e in csv.DictReader(open(FC / CFG["val_yolo_events"])) if e["kind"] in ("tp", "misclass")]
    for i, e in enumerate(ev):
        meta = val_paths[e["file_name"]]
        im = load_photo(meta["path"], int(meta["ann_width"]), int(meta["ann_height"]))
        x0, y0, x1, y1 = eval(e["box"])                       # "(x0, y0, x1, y1)" written by our own script
        crop, size = square_crop(im, x0, y0, x1, y1)
        cid = f"val_yolo_{i:04d}"
        crop.save(OUT / "val" / f"{cid}.png")
        rows.append(dict(crop_id=cid, split="val", box_source="yolo", file_name=e["file_name"], object_id=e["object_id"],
                         family=e["true"], box_px=round(size, 1), x0=x0, y0=y0, x1=x1, y1=y1,
                         yolo_family=e["pred"], yolo_score=e["conf"], matched_gt="yes"))

    # ---- test: human boxes ---------------------------------------------------------------
    tdir = FC / CFG["test_images"]
    obj_of = {}
    man = FC / "test_set/test_manifest.csv"
    if man.exists():
        for r in csv.DictReader(open(man)):
            obj_of[r.get("file_name") or r.get("release_name", "")] = r.get("object_group", "")
    gt_by_file = {}
    for r in csv.DictReader(open(FC / CFG["test_gt"])):
        if r["label"] == "bonji" and r["role"] == "target" and r["reading"] in FAM:
            gt_by_file.setdefault(r["file_name"], []).append(r)
    (OUT / "test").mkdir(parents=True, exist_ok=True)
    for f, gts in gt_by_file.items():
        im = Image.open(tdir / f).convert("RGB")
        for r in gts:
            x0, y0, x1, y1 = (float(r[k]) for k in ("x0", "y0", "x1", "y1"))
            crop, size = square_crop(im, x0, y0, x1, y1)
            cid = f"test_gt_{r['cvat_shape_id']}"
            crop.save(OUT / "test" / f"{cid}.png")
            rows.append(dict(crop_id=cid, split="test", box_source="gt", file_name=f, object_id=obj_of.get(f, f),
                             family=FAM[r["reading"]], box_px=round(size, 1), x0=x0, y0=y0, x1=x1, y1=y1,
                             yolo_family="", yolo_score="", matched_gt=""))

    # ---- test: YOLO boxes, matched to ground truth at IoU >= 0.5 (one-to-one, by score) ---
    def iou(a, b):
        ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
        return ix * iy / u if u else 0
    preds = {}
    for p in csv.DictReader(open(FC / CFG["test_yolo_predictions"])):
        if float(p["score"]) >= 0.25:
            preds.setdefault(p["file"], []).append(p)
    k = 0
    for f, ps in preds.items():
        im = Image.open(tdir / f).convert("RGB")
        gts = [(FAM[r["reading"]], tuple(float(r[c]) for c in ("x0", "y0", "x1", "y1"))) for r in gt_by_file.get(f, [])]
        used = set()
        for p in sorted(ps, key=lambda p: -float(p["score"])):
            b = tuple(float(p[c]) for c in ("x0", "y0", "x1", "y1"))
            best = max(((iou(b, g[1]), j) for j, g in enumerate(gts) if j not in used), default=(0, None))
            match = best[1] if best[0] >= 0.5 else None
            if match is not None:
                used.add(match)
            crop, size = square_crop(im, *b)
            cid = f"test_yolo_{k:04d}"; k += 1
            crop.save(OUT / "test" / f"{cid}.png")
            rows.append(dict(crop_id=cid, split="test", box_source="yolo", file_name=f, object_id=obj_of.get(f, f),
                             family=gts[match][0] if match is not None else "none", box_px=round(size, 1),
                             x0=b[0], y0=b[1], x1=b[2], y1=b[3], yolo_family=p["fam"], yolo_score=p["score"],
                             matched_gt="yes" if match is not None else "no"))

    with open(OUT / "crops.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} crops written to {OUT}")


if __name__ == "__main__":
    main()
