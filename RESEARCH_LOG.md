# Research log: Project 04 FINAL

Dated record of how the question developed. Entries marked **[AI conversation]** summarize a
conversation with Claude (Claude Code) and the decisions I made in it. Entries marked
**[my notes]** are mine. Add your own reflections under each date.

## Before this project (evidence already on disk)

- 2025-06: Photographs at Gokokuji, Tōji, Enmadō, Toganji, Okunoin (file names 20250604–20250613). Published as BODIS V0.1 on Zenodo.
- 2026-07-19/20: Photographs at Okunoin (Kōyasan) and Zentsūji. Zentsūji became BODIS N0.5 (132 photos, 618 bonji).
- 2026-10-13/14: Project 2. Question: *can a computer tell bonji from not-bonji?* HOG + logistic regression on character images reached 78.84% balanced accuracy. Faster R-CNN found only 20 of 194 bonji in full photos. (Project02_ML repo, AI_USE_LOG.md.)
- 2026-10-16: Question narrowed: *is the hard part reading or finding?* Five gorintō families (A, VA, RA, HA, KHA), YOLO26n at 640 vs 1024 px, split by monument. Validation: 82–93% right family among found, but most characters missed. (`bodis_five_class/results/experiment_report.md`.)
- 2026-10-17: Held-out test, 21 photos / 15 monuments / 147 bonji (Okunoin + Shibuya). Recall 30% (640) → 49% (1024) → 54% (tiles); 72/80 found characters read right. Weathering augmentation dropped recall to 31%. Gorintō completion was tried on validation and not selected (added more false boxes than correct tiers).

## 2026-12-07 [AI conversation]

- Read the Project 04 rubric together with my SPIE Photonics West abstract.
- I asked whether "ResNet vs YOLO" fits the rubric. Finding: A*, ML and RL are assessed as how they changed my thinking (criterion 1), not as required code. ResNet and YOLO are ML.
- Problem with a plain ResNet-vs-YOLO race: YOLO finds and reads; ResNet only reads. Decided: YOLO stays the finder; compare readers on the same boxes.
- I proposed fusing Japanese-text knowledge (kuzushiji) with Brahmic knowledge (Devanagari). Checked: kuzushiji datasets are book scans, not stone; no public model for Japanese stone text was found; no public Siddhaṃ character dataset was found. Closest Brahmic stone-like data: InscriptionOCR (synthetic stone-textured Brahmi, CC BY-NC). Kuzushiji-Kanji and Kuzushiji-49 are public (CC BY-SA).
- Decided question: **which background knowledge helps a model read bonji: Japanese brush script, Brahmic script, both, or everyday photos?** Readers are pretrained differently, fine-tuned on the same 328 bonji, tested on the same 147.
- Added a no-training test of my claim that A/VA/RA/HA/KHA are close to Devanagari.
- Gorintō order (earth → space) will be added as a context step after reading, for both ResNet and ConvNeXt. This is my A*-style idea: knowledge guiding the decision.
- Everything trains on my MacBook Air (M1, 8 GB). No new annotation.

**[my notes]** _Why I think the brush + Brahmic combination should work:_

## 2026-12-07 [AI conversation] Day 1: crops

- `src/make_crops.py` cut 697 character images from existing boxes, at full phone resolution with a 10% margin, padded square.
  - Human boxes ("perfect finder"): train 328, val 83, test 147 (same split as the SPIE experiment, by monument: 31 / 8 / 15 objects).
  - YOLO 1024 px boxes ("real finder"): val 34, test 105 (80 match a real bonji; YOLO read 72 of those right, reproducing the SPIE 72/80).
- Checked a contact sheet of 60 crops by eye: boxes land on the right characters.

## 2026-12-07 [AI conversation] Scope decided

- I narrowed the project: **identification only.** Question: once a bonji is found, which model best identifies which of the five it is? Detection is parked.
- Models: ResNet, ConvNeXt-Tiny, and a YOLO classifier trained on the same crops (my choice, so all three see identical inputs).
- "Frameworks" = software libraries (torchvision, timm, Ultralytics). Pretraining: ImageNet only for now.
- Dropped Brahmi data (too different from bonji). A Japanese-language search found no public reader model for Japanese stone text; the closest work finds text regions on stone monuments but doesn't read characters.
- Full plan in PROJECT_PLAN.md.

**[my notes]** _Why I chose to focus on identification first:_

## 2026-12-07 [AI conversation] Why not Brahmi; what pretraining to use

My reasons for rejecting Brahmi stone data (from my own message):
- Most old Brahmi stones carry a script that looks very different from bonji.
- South Indian inscriptions I have seen are carved much shallower; Japanese bonji are larger and cut deeper.
- Brahmi inscriptions are full running text, so models for them learn whole words and sentences. A bonji is usually one seed syllable on its own.
- What I do take from that: in a language, neighbouring letters help you read each one. For A-VA-RA-HA-KHA the "neighbours" are the gorintō order (earth to space), so I can use the order directly instead of borrowing anything from Brahmi.

Pretraining: ImageNet stays the shared baseline for all three models. Possible upgrade to test: the larger ImageNet-22k version of ConvNeXt.

Follow-up for later: contact the Nara National Research Institute for Cultural Properties (奈良文化財研究所) about their stone-inscription reading project (KAKEN 16K21522) to exchange ideas.

## 2026-12-07 [AI conversation] Lineup locked

- I asked whether YOLO is even needed for identification. Decision: keep YOLO26n-cls as the **baseline** (it is the reader family inside my SPIE system, and the smallest model), with **ResNet-50** and **ConvNeXt-Tiny** as contenders, all on ImageNet-1k. Follow-up: ConvNeXt-Tiny pretrained on ImageNet-22k (one change only).
- PyCharm is the IDE; the project has its own `.venv` (Python 3.13, torch 2.10, timm, Ultralytics).

## 2026-12-07 [AI conversation] Training code and tuning started

- `src/train_reader.py`: one training loop for all four readers (fine-tune all layers, AdamW, cosine schedule, label smoothing 0.1, 30 epochs, no mirror flips, small tilt/zoom/colour/blur augmentation).
- Smoke test, 1 epoch at 224 px: YOLO26n-cls ~16 s/epoch, ResNet-50 ~19 s, ConvNeXt-Tiny ~26 s on the M1.
- **320 px input does not fit:** ConvNeXt at 320 px pushed ~12.8 GB into swap on the 8 GB Mac, so it was stopped. Input size is fixed at 224 px for every reader.
- `src/tune.py` started: 3 learning rates (1e-4, 3e-4, 1e-3) x 2 seeds per reader, validation only. Test set not touched.
- Checked the evaluation code's detector subset: it reproduces the SPIE detector's 80 found / 72 read right.

## 2026-12-07 [AI conversation] Smoke tests: 21 of 21 pass

`tests/smoke_tests.py` (PyCharm: "0 Smoke tests"), all on CPU, record in `results/smoke_tests.txt`. No test puts a model prediction on a test crop; evaluation is checked with made-up predictions.
- Data: counts match the SPIE experiment exactly; no monument, photo or identical file shared between splits; crops re-cut from the source photos match pixel for pixel; labels match the annotations.
- Two things the tests caught:
  - 203 crops are 1 px off square from rounding. Harmless (every crop is resized to 224x224), so left as is; tuning had already started on these crops.
  - A fingerprint check flagged one test crop (Okunoin 9686, VA) as looking like a training crop (Zentsūji 9906, VA). Checked by eye: two different carvings at two different temples, each a VA at the edge of a sphere. Not a leak.
- Models: all four load their pretrained weights (not random), have a 5-class head, and every layer trains. With the 5-class head: YOLO26n-cls 1.5 M, ResNet-50 23.5 M, ConvNeXt-Tiny 27.8 M parameters.
- Training: each model can memorise 10 crops (loss to ~0, 100%), which shows gradients reach every layer; same seed gives identical results on CPU.
- Tuning picks the best validation learning rate; final runs refuse to start until tuning is complete; evaluation gives exactly the expected numbers for made-up readers (perfect, always wrong, A-only, right in 3 of 5 seeds), resamples whole monuments, and reproduces the SPIE detector's 80 found / 72 read right.

Early tuning observation: YOLO26n-cls validation accuracy was 82% (lr 1e-4), 87% (3e-4), 92% (1e-3). Its best learning rate is the largest one tried.

## 2026-12-08 [AI conversation] Learning-rate grid widened to include 0.003

- Overnight the original pipeline ran to the end (tuning, 5-seed final runs, one test evaluation, finished 06:05) before I had decided about the grid. Selected learning rates: YOLO26n-cls 1e-3, ResNet-50 1e-3, ConvNeXt-Tiny 3e-4, ConvNeXt-Tiny 22k 3e-4. Two readers picked the largest rate tried.
- Decision (based on validation only, made before looking at the test numbers): add lr 3e-3 for all four readers, same 2 seeds, validation only, then redo the selection.
- The first test run is kept unchanged and read-only in `results/final_grid3lr/` (with its selection and tuning table). Final runs whose selected rate does not change are reused, not retrained. Both test runs will be reported: the 3-rate grid as the first run, the 4-rate grid as the result after this one change.
- Queue: `run_extended_grid.sh` (tune.py, then final_runs.py, then evaluate.py).
- [my notes]

## 2026-12-08 [AI conversation] Extended grid finished: selection unchanged, test numbers identical

- lr 3e-3 (validation accuracy, 2 seeds): YOLO26n-cls 86.7 / 90.4% (1e-3 was 90.4 / 92.8%); ResNet-50 89.2 / 80.7%; ConvNeXt-Tiny 24.1 / 92.8%; ConvNeXt-Tiny 22k 24.1 / 24.1%. 24.1% means the model collapsed to answering one class every time: 3e-3 is too high for ConvNeXt.
- Selected rates did not change (YOLO 1e-3, ResNet-50 1e-3, both ConvNeXt 3e-4), so all 20 final runs were reused and the evaluation output is identical, file for file, to the first run archived in `results/final_grid3lr/`. In effect the test set was scored once.
- Test accuracy (mean of 5 seeds, 147 crops, 95% interval from resampling whole monuments): YOLO26n-cls 79.5% (70.3–89.8), ResNet-50 78.9% (71.7–87.1), ConvNeXt-Tiny 80.7% (74.1–88.7), ConvNeXt-Tiny 22k 78.5% (71.6–87.0).
- Paired differences: every interval includes zero. ConvNeXt-Tiny minus YOLO +1.2 points (-3.3 to +5.6). 22k minus 1k -2.2 points (-4.7 to +0.2). With 147 test crops from 15 monuments, the four readers cannot be told apart; an 18x larger model did not read better than the 1.5 M baseline.
- Hardest class is VA for every reader (53–59%). A is 94–100%.
- On the 80 bonji the SPIE detector found, all readers score 88–92% (detector's own reading 90%). On the 67 it missed, 65–72%: the crops the detector misses are harder to read too.
- Largest crops (>400 px, n=15) are worst for every reader (59–69%), the same pattern as the SPIE detector.
- [my notes]

## 2026-12-09 [AI conversation] Gorintō order step: design and validation choice (written before the test run)

- `src/order.py`. Boxes in one photo are grouped into columns by position only (centres within 0.5 box widths sideways, gap at most 2 box heights); on train, 96.7% of neighbouring pairs in such columns follow KHA, HA, RA, VA, A from the top. The earlier grouping code in Project_2_ML split faces using the true labels, so that part was dropped (it would leak answers).
- For each column an A* search picks the labels with the lowest cost: the reader's surprise (-log p) for each label plus a penalty LAMBDA for each neighbouring pair out of order. The heuristic (each remaining box's cheapest -log p) never overestimates, so A* returns the cheapest labelling; checked against trying every labelling on 400 random columns (smoke test I1).
- LAMBDA chosen on validation (5 final seeds' val predictions). Grid 0, 0.5, 1, 2, 4, hard; ties to the larger LAMBDA (rule fixed before running).
- Validation accuracy, reader alone -> with order (LAMBDA 4 = hard, identical): YOLO26n-cls 90.8 -> 93.0%; ResNet-50 88.9 -> 90.8%; ConvNeXt-Tiny 92.5 -> 94.0%; ConvNeXt-Tiny 22k 93.3 -> 94.7%. Chosen: hard order for all four.
- Validation has 83 crops; 60 of them sit in columns of 2 or more, so 23 crops are never touched by this step.
- Next: one run on test with the hard order (`python src/order.py test`).
- [my notes]

## 2026-12-09 [AI conversation] Gorintō order step: test result (one run, hard order chosen on validation)

- Test accuracy, reader alone -> with order (mean of 5 seeds, 147 crops; difference with 95% interval from resampling whole monuments, paired):
  - YOLO26n-cls 79.5 -> 87.5% (+8.0 points, +4.6 to +10.8)
  - ResNet-50 78.9 -> 86.4% (+7.5, +5.0 to +10.0)
  - ConvNeXt-Tiny 80.7 -> 89.0% (+8.3, +5.4 to +10.9)
  - ConvNeXt-Tiny 22k 78.5 -> 87.9% (+9.4, +5.6 to +12.2)
  Every interval is above zero; in none of the 10,000 resamples did the order step do worse.
- Labels changed over 5 seeds (test): fixed / broke / wrong to another wrong: YOLO 59/0/13, ResNet-50 60/5/15, ConvNeXt-Tiny 63/2/20, ConvNeXt-Tiny 22k 70/1/24. On validation it broke 5 per reader, so it is not free.
- Biggest gains: KHA (ConvNeXt-Tiny 88 -> 99%) and HA (80 -> 95%), the top tiers. VA stays the hardest letter (53 -> 61%).
- Test has 115 of 147 crops in columns of 2+ boxes, validation 60 of 83, which is one reason the gain is larger on test than on validation (+1.5 to +2 points). The test photos are mostly whole Okunoin gorintō.
- After the order step the readers are still tied: ConvNeXt-Tiny minus YOLO +1.5 points (-1.5 to +4.2).
- Sensitivity (reported only, not used to choose): test accuracy rises steadily with LAMBDA for every reader (e.g. ConvNeXt-Tiny 80.7, 83.1, 84.5, 86.1, 88.8, 89.0% for LAMBDA 0, 0.5, 1, 2, 4, hard).
- Main finding: knowing where a syllable sits on the monument helped more (+8 points) than an 18x bigger model or 22k pretraining (no measurable gain).
- Caveat: the step uses the human boxes' positions. With a real detector, missed boxes break columns apart, so the gain in a full pipeline will be smaller.
- [my notes]
