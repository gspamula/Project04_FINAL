# Project 04 plan (agreed 2026-12-07)

## Question

Finding a bonji and identifying it are two different jobs. In the SPIE experiment, YOLO found
only about half of the test bonji (49% at 1024 px), but read 90% of the ones it found (72/80).

**This project studies identification only:** given a bonji that has already been found
(the human box), which model best says which of the five it is: A (earth), VA (water),
RA (fire), HA (wind) or KHA (space)? Detection is parked for later.

## Models compared

| Role | Model | Library | Pretraining | Parameters (with the 5-class head) |
|---|---|---|---|---|
| Baseline | YOLO26n-cls (the reader family inside the SPIE system) | Ultralytics | ImageNet-1k | 1.5 M |
| Contender | ResNet-50 (2015 design) | torchvision | ImageNet-1k | 23.5 M |
| Contender | ConvNeXt-Tiny (2022 design) | timm | ImageNet-1k | 27.8 M |
| One-change follow-up | ConvNeXt-Tiny | timm | **ImageNet-22k** | 27.8 M |

ResNet-50 and ConvNeXt-Tiny are almost the same size, so a difference between them comes from
design, not size. The 22k run changes only the pretraining. All four are trained by the same
loop (`src/train_reader.py`) so the training recipe is identical; each network comes from its
usual library.

Same crops, same splits, same tuning budget for every model. Pretraining is ImageNet only
(no script-specific pretraining in this round). "Frameworks" means software libraries.

Reference only (not part of the main comparison): the SPIE YOLO detector's own labels,
72 of the 80 bonji it found.

## Data (no new annotation)

- Train 328 / validation 83 / test 147 character crops, cut from the human boxes at full phone
  resolution (`src/make_crops.py`). Split by physical monument, identical to the SPIE experiment.
- Train + validation: BODIS N0.5 (Zentsūji) and the 2025 Gokokuji CVAT task (includes V0.1).
- Test: 21 unreleased photos, 15 monuments (Okunoin, Kōyasan, plus one Shibuya cemetery).

## Rules for a fair test

1. Tune hyperparameters (learning rate, input size, how many layers are fine-tuned,
   augmentation, epochs) on train/validation only. Same number of trials per model.
   Grid actually used: learning rate 1e-4, 3e-4, 1e-3, 3e-3 x 2 seeds, input 224, 30 epochs,
   full fine-tune. (3e-3 added on 2026-12-08 because two readers peaked at 1e-3; see research log.)
2. No flips or rotations that would change a character's shape.
3. Freeze every choice, then run the test set once.
4. Repeat the final training with 5 seeds; report mean and spread.
5. Confidence intervals by resampling whole monuments (not single characters).
6. Report accuracy, per-class accuracy, a confusion matrix, and accuracy by character size.
   Baselines: chance 20%, always-guess-most-common.

## Second step: gorintō order (A* search)

Done in `src/order.py`, applied to all four readers (it costs nothing to run). Boxes in a photo
are grouped into columns by position only; in each column an A* search picks the labels with
the lowest cost = reader's surprise (-log p) + LAMBDA x out-of-order neighbours, using the fixed
order KHA, HA, RA, VA, A from the top. LAMBDA chosen on validation (hard order), then one
test run. Pillars and sotoba that copy the order are included; single boxes are left as read.
Results: `results/order/` and the research log entry of 2026-12-09.

Run: `python src/order.py val`, then `python src/order.py test`.

## Later

- Detection (finding the bonji) is parked.
- Contact Nara National Research Institute for Cultural Properties about stone-inscription reading.

## Hardware

MacBook Air M1, 8 GB, everything local.
