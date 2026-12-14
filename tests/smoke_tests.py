"""Smoke tests for Project 04. Run:  .venv/bin/python tests/smoke_tests.py   (PyCharm: "0 Smoke tests")

Everything runs on the CPU so it can run while training uses the Apple GPU. No test ever puts a
model's prediction on a test-set crop: evaluation is checked with made-up predictions only.

Groups
  A  data: counts, files, splits, leakage, labels, crop geometry
  B  augmentation: sizes, no mirror flips, deterministic evaluation transform
  C  readers: build, pretrained weights, 5-class head, logits, gradients, normalisation
  D  training: tiny over-fit test per reader, seed reproducibility, predict() output, CLI end to end
  E  tuning selection logic (made-up results)
  F  final-run guard
  G  evaluation logic (made-up predictions with known answers), bootstrap, detector subset
  H  test-set isolation (code inspection)
"""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from collections import Counter
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import readers  # noqa: E402
from readers import CLASSES, READERS, build, load_rows  # noqa: E402

torch.set_num_threads(4)
RESULTS = []
CROPS_CSV = ROOT / "data/crops/crops.csv"
FC = Path(json.load(open(ROOT / "config/paths.json"))["five_class_root"])


def test(fn):
    def run():
        t0 = time.time()
        try:
            note = fn()
            RESULTS.append((fn.__name__, "PASS", note or "", time.time() - t0))
        except Exception as e:  # report and keep going
            RESULTS.append((fn.__name__, "FAIL", f"{type(e).__name__}: {e}", time.time() - t0))
            traceback.print_exc()
    run.__name__ = fn.__name__
    return run


def crops():
    return list(csv.DictReader(open(CROPS_CSV)))


# ---------------------------------------------------------------- A  data
@test
def A1_counts_match_spie_experiment():
    c = Counter((r["split"], r["box_source"]) for r in crops())
    assert c[("train", "gt")] == 328 and c[("val", "gt")] == 83 and c[("test", "gt")] == 147, c
    fam = {s: Counter(r["family"] for r in crops() if r["split"] == s and r["box_source"] == "gt") for s in ("train", "val", "test")}
    assert fam["val"] == Counter(A=20, VA=16, RA=14, HA=17, KHA=16), fam["val"]       # SPIE experiment_report.md
    assert sum(fam["train"].values()) + sum(fam["val"].values()) == 411
    assert fam["train"] + fam["val"] == Counter(A=99, VA=82, RA=68, HA=83, KHA=79), fam["train"] + fam["val"]
    return f"train/val/test = 328/83/147; train+val families = A99 VA82 RA68 HA83 KHA79"


@test
def A2_every_crop_file_exists_and_opens():
    from PIL import Image
    bad = []
    for r in crops():
        p = ROOT / "data/crops" / r["split"] / f"{r['crop_id']}.png"
        try:
            im = Image.open(p); im.load()
            if abs(im.size[0] - im.size[1]) > 1 or min(im.size) < 8:     # 1 px from rounding; resized to square later
                bad.append((r["crop_id"], im.size))
        except Exception as e:
            bad.append((r["crop_id"], str(e)))
    assert not bad, bad[:5]
    return f"{len(crops())} crops open, all square to within 1 px (rounding)"


@test
def A3_no_monument_or_photo_shared_between_splits():
    rows = [r for r in crops() if r["box_source"] == "gt"]
    objs = {s: {r["object_id"] for r in rows if r["split"] == s} for s in ("train", "val", "test")}
    files = {s: {r["file_name"] for r in rows if r["split"] == s} for s in ("train", "val", "test")}
    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        assert not objs[a] & objs[b], (a, b, objs[a] & objs[b])
        assert not files[a] & files[b], (a, b, files[a] & files[b])
    return f"monuments train/val/test = {len(objs['train'])}/{len(objs['val'])}/{len(objs['test'])}, no overlap"


@test
def A4_no_identical_source_photos_across_splits():
    """md5 of the source photo files: train/val photos vs the 21 test photos."""
    imgs = {r["file_name"]: r["path"] for r in csv.DictReader(open(FC / "data/images.csv"))}
    trainval = {r["file_name"] for r in crops() if r["split"] in ("train", "val")}
    h_tv = {hashlib.md5(open(imgs[f], "rb").read()).hexdigest() for f in trainval}
    test_files = {r["file_name"] for r in crops() if r["split"] == "test"}
    h_te = {hashlib.md5(open(FC / "test_set/images" / f, "rb").read()).hexdigest() for f in test_files}
    assert not h_tv & h_te
    return f"{len(trainval)} train/val photos vs {len(test_files)} test photos: no identical files"


@test
def A5_no_near_duplicate_crops_across_splits():
    """16x16 average-hash (256 bits) of every human-box crop; a train crop should not look identical to a
    test crop. (An 8x8 hash flagged two different VA carvings, Okunoin 9686 vs Zentsuji 9906, checked by eye.)"""
    from PIL import Image

    def ahash(p):
        a = np.asarray(Image.open(p).convert("L").resize((16, 16), Image.BILINEAR), float)
        return (a > a.mean()).flatten()
    rows = [r for r in crops() if r["box_source"] == "gt"]
    H = {r["crop_id"]: (r["split"], ahash(ROOT / "data/crops" / r["split"] / f"{r['crop_id']}.png")) for r in rows}
    tr = [(k, h) for k, (s, h) in H.items() if s in ("train", "val")]
    te = [(k, h) for k, (s, h) in H.items() if s == "test"]
    dist = [(int(np.sum(ha != hb)), a, b) for a, ha in te for b, hb in tr]
    close = [d for d in dist if d[0] <= 16]

    def ncc(a, b):   # pixel correlation at 64x64: a true duplicate is ~1.0
        x = [np.asarray(Image.open(ROOT / "data/crops" / H[c][0] / f"{c}.png").convert("L").resize((64, 64)), float).ravel()
             for c in (a, b)]
        x = [(v - v.mean()) / (v.std() + 1e-9) for v in x]
        return float(np.mean(x[0] * x[1]))
    checked = [(round(ncc(a, b), 2), a, b) for _, a, b in close]
    dupes = [c for c in checked if c[0] > 0.9]
    assert not dupes, dupes
    return (f"{len(te)} test x {len(tr)} train/val crops: {len(close)} hash look-alike(s), pixel correlation "
            f"{', '.join(str(c[0]) for c in checked) or 'n/a'} (duplicate would be > 0.9)")


@test
def A6_labels_and_classes():
    for split in ("train", "val", "test"):
        rows = load_rows(split)
        assert all(0 <= r["label"] < 5 for r in rows), split
        assert all(CLASSES[r["label"]] == r["family"] for r in rows)
    assert CLASSES == ["A", "VA", "RA", "HA", "KHA"]
    return "every human-box crop has one of the 5 labels"


@test
def A7_crop_size_matches_annotation_box():
    ann = {a["ann_id"].replace(":", "-"): a for a in csv.DictReader(open(FC / "data/annotations.csv"))}
    n = 0
    for r in crops():
        if r["box_source"] != "gt" or r["split"] == "test":
            continue
        a = ann[r["crop_id"].split("_gt_")[1]]
        assert abs(float(r["box_px"]) - max(float(a["w"]), float(a["h"]))) < 0.2, r["crop_id"]
        assert a["family"] == r["family"] and a["role"] == "target"
        n += 1
    gt = {f"test_gt_{g['cvat_shape_id']}": g for g in csv.DictReader(open(FC / "test_set/cvat_v2_reviewed/gt_reviewed.csv"))}
    for r in crops():
        if r["split"] == "test" and r["box_source"] == "gt":
            g = gt[r["crop_id"]]
            assert g["role"] == "target" and g["label"] == "bonji"
            assert abs(float(r["box_px"]) - max(float(g["x1"]) - float(g["x0"]), float(g["y1"]) - float(g["y0"]))) < 0.2
            n += 1
    return f"{n} crops: size and label match the source annotation"


@test
def A8_crop_pixels_match_source_photo():
    """Re-cut 6 random crops straight from the source photos and compare pixels."""
    from PIL import Image
    sys.path.insert(0, str(ROOT / "src"))
    import make_crops as mc
    rng = np.random.default_rng(3)
    rows = [r for r in crops() if r["box_source"] == "gt"]
    imgs = {r["file_name"]: r for r in csv.DictReader(open(FC / "data/images.csv"))}
    for i in rng.choice(len(rows), 6, replace=False):
        r = rows[i]
        if r["split"] == "test":
            im = Image.open(FC / "test_set/images" / r["file_name"]).convert("RGB")
        else:
            m = imgs[r["file_name"]]
            im = mc.load_photo(m["path"], int(m["ann_width"]), int(m["ann_height"]))
        c, _ = mc.square_crop(im, *(float(r[k]) for k in ("x0", "y0", "x1", "y1")))
        saved = Image.open(ROOT / "data/crops" / r["split"] / f"{r['crop_id']}.png").convert("RGB")
        assert np.abs(np.asarray(c, int) - np.asarray(saved, int)).max() <= 1, r["crop_id"]
    return "6 random crops re-cut from source photos: identical pixels"


# ---------------------------------------------------------------- B  augmentation
@test
def B1_transforms_shape_and_no_flips():
    import torchvision.transforms as T
    from train_reader import transforms
    tr = transforms(224, readers.IMAGENET_MEAN, readers.IMAGENET_STD, True)
    ev = transforms(224, readers.IMAGENET_MEAN, readers.IMAGENET_STD, False)
    kinds = [type(t).__name__ for t in tr.transforms]
    assert not any("Flip" in k for k in kinds), kinds
    rot = next(t for t in tr.transforms if isinstance(t, T.RandomRotation))
    assert tuple(rot.degrees) == (-10.0, 10.0)
    r = load_rows("val")[0]
    a, b = ev(r["image"]), ev(r["image"])
    assert a.shape == (3, 224, 224) and torch.equal(a, b), "evaluation transform must be deterministic"
    assert tr(r["image"]).shape == (3, 224, 224)
    return f"train pipeline: {', '.join(kinds)}; eval deterministic"


# ---------------------------------------------------------------- C  readers
EXPECTED_PARAMS = {"yolo26n_cls": (1.0e6, 3.5e6), "resnet50": (23e6, 26e6), "convnext_t": (27e6, 29e6), "convnext_t22k": (27e6, 29e6)}


@test
def C1_readers_build_with_5_outputs_and_grads():
    notes = []
    for name in READERS:
        m, mean, std = build(name)
        n = readers.n_params(m)
        lo, hi = EXPECTED_PARAMS[name]
        assert lo <= n <= hi, (name, n)
        assert all(p.requires_grad for p in m.parameters()), name
        x = torch.randn(2, 3, 224, 224)
        m.train(); yt = m(x)
        m.eval(); ye = m(x)
        assert yt.shape == (2, 5) and ye.shape == (2, 5), (name, yt.shape, ye.shape)
        assert not torch.allclose(ye.sum(1), torch.ones(2)), f"{name}: eval output looks like probabilities, not logits"
        if name == "yolo26n_cls":
            assert mean == (0.0, 0.0, 0.0) and std == (1.0, 1.0, 1.0)
        else:
            assert mean == readers.IMAGENET_MEAN
        notes.append(f"{name} {n / 1e6:.1f}M")
    return ", ".join(notes)


@test
def C2_pretrained_backbone_loaded_not_random():
    """Two builds must share identical backbone weights (loaded from file); a random init would differ."""
    for name in READERS:
        torch.manual_seed(1); a, _, _ = build(name)
        torch.manual_seed(2); b, _, _ = build(name)
        sa, sb = a.state_dict(), b.state_dict()
        keys = [k for k in sa if sa[k].dtype.is_floating_point and sa[k].numel() > 1000]
        same = [k for k in keys if torch.equal(sa[k], sb[k])]
        assert len(same) >= len(keys) - 2, (name, len(same), len(keys))   # only the new 5-class head may differ
    return "backbones identical across builds; only the new head is random"


@test
def C3_pretrained_features_are_meaningful():
    """A pretrained network should give more similar features for two views of the same crop than
    for two different crops (sanity check that ImageNet weights, not noise, are in place)."""
    from train_reader import transforms
    rows = load_rows("val")[:8]
    out = []
    for name in READERS:
        m, mean, std = build(name); m.eval()
        tf = transforms(224, mean, std, False)
        x = torch.stack([tf(r["image"]) for r in rows])
        x2 = torch.stack([tf(r["image"].rotate(3)) for r in rows])
        feats = {}

        def hook(_, __, o):
            feats["f"] = o.flatten(1)
        layer = {"resnet50": lambda m: m.avgpool, "convnext_t": lambda m: m.head.global_pool,
                 "convnext_t22k": lambda m: m.head.global_pool, "yolo26n_cls": lambda m: m.net.model[-1].pool}[name](m)
        h = layer.register_forward_hook(hook)
        with torch.no_grad():
            m(x); f1 = torch.nn.functional.normalize(feats["f"], dim=1)
            m(x2); f2 = torch.nn.functional.normalize(feats["f"], dim=1)
        h.remove()
        same = (f1 * f2).sum(1).mean().item()
        diff = (f1 @ f1.T)[~torch.eye(8, dtype=bool)].mean().item()
        assert same > diff, (name, same, diff)
        out.append(f"{name} same {same:.2f} > different {diff:.2f}")
    return "; ".join(out)


# ---------------------------------------------------------------- D  training
def tiny_overfit(name, steps=40, n=10, lr=None):
    from train_reader import Crops, transforms
    torch.manual_seed(0)
    m, mean, std = build(name)
    rows = load_rows("train")
    rows = [next(r for r in rows if r["family"] == c) for c in CLASSES] + [r for r in rows if r["family"] == "A"][1:n - 4]
    tf = transforms(224, mean, std, False)
    x = torch.stack([tf(r["image"]) for r in rows]); y = torch.tensor([r["label"] for r in rows])
    opt = torch.optim.AdamW(m.parameters(), lr=lr or 1e-3)
    m.train(); first = None
    for _ in range(steps):
        loss = torch.nn.functional.cross_entropy(m(x), y)
        opt.zero_grad(); loss.backward(); opt.step()
        first = first if first is not None else loss.item()
    m.eval()
    with torch.no_grad():
        acc = (m(x).argmax(1) == y).float().mean().item()
    return first, loss.item(), acc


@test
def D1_each_reader_can_memorise_10_crops():
    out = []
    for name in READERS:
        first, last, acc = tiny_overfit(name, lr=1e-3 if name == "yolo26n_cls" else 3e-4)
        assert last < 0.5 * first and acc == 1.0, (name, first, last, acc)
        out.append(f"{name} loss {first:.2f}->{last:.3f}, acc {acc:.0%}")
    return "; ".join(out)


@test
def D2_same_seed_same_result_on_cpu():
    r1 = tiny_overfit("yolo26n_cls", steps=3)
    r2 = tiny_overfit("yolo26n_cls", steps=3)
    assert r1 == r2, (r1, r2)
    return f"two runs, seed 0: identical losses {r1[0]:.5f}, {r1[1]:.5f}"


@test
def D3_predict_returns_probabilities_in_order():
    from train_reader import predict, transforms
    m, mean, std = build("yolo26n_cls")
    rows = load_rows("val")
    p = predict(m, rows, transforms(224, mean, std, False), "cpu", batch=16)
    assert p.shape == (len(rows), 5)
    assert np.allclose(p.sum(1), 1, atol=1e-4) and (p >= 0).all()
    p1 = predict(m, rows[:5], transforms(224, mean, std, False), "cpu")
    assert np.allclose(p[:5], p1, atol=1e-5), "batching must not change predictions or their order"
    return f"{len(rows)} val crops, rows sum to 1, order stable across batch sizes"


@test
def D4_train_reader_cli_end_to_end():
    with tempfile.TemporaryDirectory(dir=ROOT / "results") as tmp:
        rel = Path(tmp).relative_to(ROOT)
        cmd = [sys.executable, str(ROOT / "src/train_reader.py"), "--reader", "yolo26n_cls", "--lr", "1e-3",
               "--epochs", "2", "--batch", "8", "--limit", "24", "--device", "cpu", "--eval", "val", "--out", str(rel)]
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-2000:]
        d = next(Path(tmp).iterdir())
        s = json.load(open(d / "summary.json"))
        assert s["device"] == "cpu" and len(s["train_loss"]) == 2 and s["val_n"] == 83 and "test_accuracy" not in s
        rows = list(csv.DictReader(open(d / "predictions_val.csv")))
        assert len(rows) == 83 and set(rows[0]) >= {"crop_id", "object_id", "box_px", "true", "pred", "p_A", "p_KHA"}
        assert not (d / "predictions_test.csv").exists()
    return "2-epoch CPU run wrote summary.json + predictions_val.csv; no test predictions"


# ---------------------------------------------------------------- E  tuning selection
@test
def E1_selection_picks_best_validation_lr():
    import tune
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        val = [r for r in crops() if r["split"] == "val" and r["box_source"] == "gt"]

        def fake(reader, lr, seed, acc, conf):
            d = tune.run_dir(reader, lr, seed, out); d.mkdir(parents=True)
            json.dump(dict(val_accuracy=acc), open(d / "summary.json", "w"))
            with open(d / "predictions_val.csv", "w", newline="") as fh:
                w = csv.writer(fh); w.writerow(["crop_id", "true", "pred", *[f"p_{c}" for c in CLASSES]])
                for r in val:
                    p = [(1 - conf) / 4] * 5; p[CLASSES.index(r["family"])] = conf
                    w.writerow([r["crop_id"], r["family"], r["family"], *p])
        for reader in READERS:
            fake(reader, 1e-4, 0, .70, .6); fake(reader, 1e-4, 1, .72, .6)
            fake(reader, 3e-4, 0, .80, .6); fake(reader, 3e-4, 1, .78, .6)          # best mean accuracy
            fake(reader, 1e-3, 0, .79, .9); fake(reader, 1e-3, 1, .79, .9)          # same mean, better log-loss
        _, sel = tune.select(out)
        assert all(sel[r]["lr"] == 1e-3 for r in READERS), sel                     # tie 0.79 vs 0.79 -> lower log-loss
        shutil.rmtree(out / "runs")
        for reader in READERS:
            fake(reader, 1e-4, 0, .70, .6); fake(reader, 1e-4, 1, .72, .6)
            fake(reader, 3e-4, 0, .82, .6); fake(reader, 3e-4, 1, .80, .6)
            fake(reader, 1e-3, 0, .79, .9); fake(reader, 1e-3, 1, .79, .9)
        _, sel = tune.select(out)
        assert all(sel[r]["lr"] == 3e-4 for r in READERS), sel
    return "highest mean validation accuracy wins; exact ties go to lower log-loss"


# ---------------------------------------------------------------- F  final-run guard
@test
def F1_final_runs_refuses_without_complete_tuning():
    with tempfile.TemporaryDirectory() as tmp:
        fake_root = Path(tmp)
        (fake_root / "results/tuning").mkdir(parents=True)
        json.dump({"resnet50": dict(lr=3e-4, size=224, epochs=30)}, open(fake_root / "results/tuning/selected.json", "w"))
        code = ("import sys; sys.path.insert(0, %r); import readers; from pathlib import Path; readers.ROOT = Path(%r); "
                "import final_runs; final_runs.ROOT = Path(%r); final_runs.main()") % (str(ROOT / "src"), tmp, tmp)
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        assert p.returncode != 0 and "tuning not finished" in (p.stderr + p.stdout), p.stderr[-500:]
        assert not (fake_root / "results/final").exists()
    return "exits before training when selected.json is missing readers"


# ---------------------------------------------------------------- G  evaluation (made-up predictions)
@test
def G1_evaluation_math_with_known_answers():
    import evaluate
    test_rows = [r for r in crops() if r["split"] == "test" and r["box_source"] == "gt"]
    found, _ = evaluate.detector_found()
    with tempfile.TemporaryDirectory() as tmp:
        final = Path(tmp)
        sel = {r: dict(lr=3e-4, size=224, epochs=30) for r in READERS}
        json.dump(sel, open(final / "selected.json", "w"))
        rules = {"yolo26n_cls": lambda r, s: r["family"],                                   # always right
                 "resnet50": lambda r, s: CLASSES[(CLASSES.index(r["family"]) + 1) % 5],     # always wrong
                 "convnext_t": lambda r, s: r["family"] if r["family"] == "A" else "VA" if r["family"] != "VA" else "RA",
                 "convnext_t22k": lambda r, s: r["family"] if s < 3 else CLASSES[(CLASSES.index(r["family"]) + 1) % 5]}
        for reader in READERS:
            for seed in range(5):
                d = final / "runs" / f"{reader}_lr0.0003_s224_seed{seed}"; d.mkdir(parents=True)
                preds = [rules[reader](r, seed) for r in test_rows]
                acc = float(np.mean([p == r["family"] for p, r in zip(preds, test_rows)]))
                json.dump(dict(test_accuracy=acc, params=1_000_000), open(d / "summary.json", "w"))
                with open(d / "predictions_test.csv", "w", newline="") as fh:
                    w = csv.writer(fh); w.writerow(["crop_id", "file_name", "object_id", "box_px", "true", "pred"])
                    for r, p in zip(test_rows, preds):
                        w.writerow([r["crop_id"], r["file_name"], r["object_id"], r["box_px"], r["family"], p])
        s = evaluate.main(final, final / "selected.json", make_figures=True)
        t = {row["reader"]: row for row in s["readers"]}
        yolo, res, cnx, c22 = (t[evaluate.NAMES[k]] for k in READERS)
        nA = sum(r["family"] == "A" for r in test_rows)
        assert yolo["test_acc"] == 1 and yolo["ci95_low"] == 1 and yolo["seed_sd"] == 0
        assert res["test_acc"] == 0 and res["ci95_high"] == 0
        assert abs(cnx["test_acc"] - nA / len(test_rows)) < 1e-3 and cnx["acc_A"] == 1 and cnx["acc_VA"] == 0
        assert abs(c22["test_acc"] - 0.6) < 1e-3, c22["test_acc"]                            # right in 3 of 5 seeds
        assert yolo["acc_detector_found"] == 1 and yolo["acc_detector_missed"] == 1
        assert s["by_detector"][0]["n"] == 80 and s["by_detector"][1]["n"] == 67
        assert s["spie_detector"] == dict(found=80, read_right=72)
        assert sum(b["n"] for b in s["by_size"]) == 147
        assert s["n_test"] == 147 and s["n_monuments"] == 15
        d = {x["comparison"]: x for x in s["differences"]}
        assert d[f"{evaluate.NAMES['resnet50']} minus {evaluate.NAMES['yolo26n_cls']}"]["observed"] == -1
        cm = np.array(s["confusion"][evaluate.NAMES["resnet50"]])
        assert cm.trace() == 0 and cm.sum() == 5 * 147
        for f in ("fig_accuracy.png", "fig_confusion.png", "fig_by_size.png", "readers_table.csv", "differences.csv"):
            assert (final / f).exists(), f
        assert len(found) == 80
    return "perfect/always-wrong/A-only/3-of-5-seeds readers give exactly the expected numbers; figures written"


@test
def G2_bootstrap_resamples_monuments_and_is_paired():
    import evaluate
    rng = np.random.default_rng(0)
    test_rows = [r for r in crops() if r["split"] == "test" and r["box_source"] == "gt"]
    meta = {r["crop_id"]: dict(object_id=r["object_id"]) for r in test_rows}
    objs = sorted({r["object_id"] for r in test_rows})
    good = set(objs[:7])
    correct = {"x": {r["crop_id"]: float(r["object_id"] in good) for r in test_rows},
               "y": {r["crop_id"]: float(r["object_id"] in good) for r in test_rows}}
    old = evaluate.B; evaluate.B = 2000
    try:
        dr = evaluate.boot(correct, meta, rng)
    finally:
        evaluate.B = old
    assert np.allclose(dr["x"], dr["y"]), "same draws must be used for every reader (paired)"
    assert dr["x"].std() > 0.05, "resampling whole monuments should give wide intervals here"
    return f"paired draws; monument-level spread {dr['x'].std():.2f}"


# ---------------------------------------------------------------- H  test-set isolation
@test
def H1_only_final_runs_and_evaluate_touch_test():
    src = {p.name: p.read_text() for p in (ROOT / "src").glob("*.py")}
    assert '"--eval", "val"' in src["tune.py"] and '"test"' not in src["tune.py"].split("def select")[0]
    assert 'default=["val"]' in src["train_reader.py"]
    users = sorted(n for n, t in src.items() if '"test"' in t or "'test'" in t)
    assert set(users) <= {"final_runs.py", "evaluate.py", "make_crops.py", "train_reader.py", "order.py"}, users
    val_part = src["order.py"].split("def run_val")[1].split("def boot_diff")[0]
    assert '"test"' not in val_part, "order.py val step must not read test"
    return f"files mentioning the test split: {', '.join(users)} (train_reader only when --eval test is passed; order.py only in its test step)"


# ---------- I. gorintō order step (made-up columns only; never test predictions) ----------
def _col(spec):
    """spec: list of dicts family->prob (missing families share the rest)."""
    out = []
    for d in spec:
        rest = (1 - sum(d.values())) / (5 - len(d))
        out.append({f: d.get(f, rest) for f in CLASSES})
    return out


@test
def I1_astar_matches_brute_force():
    """A* must always find the cheapest labelling: compare with trying all 5^n labellings."""
    import order
    rng = np.random.default_rng(0)
    n_cases = 0
    for _ in range(400):
        n = int(rng.integers(1, 7))
        probs = [dict(zip(CLASSES, rng.dirichlet(np.ones(5) * rng.choice([0.3, 1, 3])))) for _ in range(n)]
        lam = float(rng.choice(order.LAMBDAS))
        a_lab, a_cost, _ = order.astar(probs, lam)
        b_lab, b_cost = order.brute(probs, lam)
        assert abs(a_cost - b_cost) < 1e-9, (probs, lam, a_lab, b_lab, a_cost, b_cost)
        n_cases += 1
    return f"{n_cases} random columns (1-6 boxes, all LAMBDAs): A* cost == brute-force cost every time"


@test
def I2_order_correction_known_cases():
    import order
    # LAMBDA 0 gives back the reader's own top answer
    probs = _col([{"A": 0.6, "VA": 0.3}, {"A": 0.9}])
    assert order.astar(probs, 0.0)[0] == ["A", "A"]
    # forcing order: the top box must be above A, and VA is its next best -> VA, A
    assert order.astar(probs, 1e6)[0] == ["VA", "A"]
    # small penalty does not override a confident reader: cost of switching > LAMBDA
    probs2 = _col([{"A": 0.95, "VA": 0.01}, {"A": 0.95}])
    assert order.astar(probs2, 0.5)[0] == ["A", "A"]
    # an already-ordered column is never changed, whatever LAMBDA
    probs3 = _col([{"KHA": 0.7}, {"HA": 0.7}, {"RA": 0.7}, {"VA": 0.7}, {"A": 0.7}])
    for lam in order.LAMBDAS:
        assert order.astar(probs3, lam)[0] == order.ORDER
    # 6 boxes cannot all be in order: hard LAMBDA still returns a labelling with the fewest breaks
    probs4 = _col([{"KHA": 0.7}, {"HA": 0.7}, {"RA": 0.7}, {"VA": 0.7}, {"A": 0.7}, {"A": 0.7}])
    lab = order.astar(probs4, 1e6)[0]
    assert sum(order.RANK[b] <= order.RANK[a] for a, b in zip(lab, lab[1:])) == 1, lab
    # h never overestimates: A* expands no more states than 6 per box
    _, _, exp = order.astar(probs4, 1.0)
    assert exp <= 6 * len(probs4), exp
    return "LAMBDA 0 = reader alone; hard LAMBDA fixes A,A -> VA,A; confident reader kept; ordered column untouched"


@test
def I3_columns_use_position_only():
    import inspect
    import order
    assert list(inspect.signature(order.columns).parameters) == ["items", "x_tol", "y_gap"]
    box = lambda x, y, s=100: dict(box=[x, y, x + s, y + s])
    # five boxes stacked with small gaps -> one column, sorted top to bottom
    stack = [box(1000, 100 + 150 * i) for i in (3, 0, 4, 1, 2)]
    cols = order.columns(stack)
    assert len(cols) == 1 and [d["box"][1] for d in cols[0]] == sorted(d["box"][1] for d in stack)
    # a second stack 3 widths to the side -> separate column
    cols = order.columns(stack + [box(1300, 100 + 150 * i) for i in range(5)])
    assert sorted(len(c) for c in cols) == [5, 5]
    # a box far below (gap > 2 heights) -> its own column
    cols = order.columns([box(1000, 100), box(1000, 500)])
    assert len(cols) == 2
    # real layout: on train, neighbouring pairs in columns follow tier order >= 90% of the time
    rows = [r for r in crops() if r["split"] == "train" and r["box_source"] == "gt"]
    by_photo = {}
    for r in rows:
        by_photo.setdefault(r["file_name"], []).append(dict(box=[float(r[k]) for k in ("x0", "y0", "x1", "y1")], fam=r["family"]))
    pairs = [(order.RANK[a["fam"]], order.RANK[b["fam"]]) for items in by_photo.values()
             for c in order.columns(items) for a, b in zip(c, c[1:])]
    ok = np.mean([a < b for a, b in pairs])
    assert ok >= 0.9, ok
    return f"grouping takes boxes only (no labels); train neighbours in tier order: {ok:.1%} of {len(pairs)} pairs"


@test
def I4_order_test_step_refuses_without_validation_choice():
    import order
    saved = order.OUT
    with tempfile.TemporaryDirectory() as d:
        order.OUT = Path(d)
        try:
            order.run_test()
        except SystemExit as e:
            assert "val" in str(e)
        else:
            raise AssertionError("run_test ran without selected_order.json")
        finally:
            order.OUT = saved
    return "order.py test exits unless LAMBDA was chosen on validation first"




def main():
    groups = [A1_counts_match_spie_experiment, A2_every_crop_file_exists_and_opens, A3_no_monument_or_photo_shared_between_splits,
              A4_no_identical_source_photos_across_splits, A5_no_near_duplicate_crops_across_splits, A6_labels_and_classes,
              A7_crop_size_matches_annotation_box, A8_crop_pixels_match_source_photo, B1_transforms_shape_and_no_flips,
              C1_readers_build_with_5_outputs_and_grads, C2_pretrained_backbone_loaded_not_random,
              C3_pretrained_features_are_meaningful, D1_each_reader_can_memorise_10_crops, D2_same_seed_same_result_on_cpu,
              D3_predict_returns_probabilities_in_order, D4_train_reader_cli_end_to_end, E1_selection_picks_best_validation_lr,
              F1_final_runs_refuses_without_complete_tuning, G1_evaluation_math_with_known_answers,
              G2_bootstrap_resamples_monuments_and_is_paired, H1_only_final_runs_and_evaluate_touch_test,
              I1_astar_matches_brute_force, I2_order_correction_known_cases, I3_columns_use_position_only,
              I4_order_test_step_refuses_without_validation_choice]
    only = sys.argv[1:]
    for g in groups:
        if not only or any(g.__name__.startswith(o) for o in only):
            g()
    print("\n" + "=" * 80)
    for name, status, note, sec in RESULTS:
        print(f"{status}  {name:52s} {sec:6.1f}s  {note}")
    n_fail = sum(s == "FAIL" for _, s, _, _ in RESULTS)
    print(f"\n{len(RESULTS) - n_fail} passed, {n_fail} failed")
    # results/smoke_tests.txt keeps the latest result of every test, so partial runs (e.g. "A B") merge in
    out = ROOT / "results/smoke_tests.txt"
    old = {}
    if out.exists():
        for line in out.read_text().splitlines():
            parts = line.split("\t")
            if len(parts) == 5:
                old[parts[1]] = line
    stamp = time.strftime("%Y-%m-%d %H:%M")
    for n, s, note, sec in RESULTS:
        old[n] = f"{s}\t{n}\t{sec:.1f}s\t{stamp}\t{note}"
    lines = [old[k] for k in sorted(old)]
    n_bad = sum(l.startswith("FAIL") for l in lines)
    out.write_text("\n".join(lines) + f"\n\n{len(lines) - n_bad} passed, {n_bad} failed (latest result of each test)\n")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
