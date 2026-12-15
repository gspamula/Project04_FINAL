<a id="top"></a>

<p align="center">
  <img src="docs/banner.svg" alt="Reading Bonji on Stone: a gorintō with its five seed syllables" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/PyTorch-2.10-EE4C2C?logo=pytorch&logoColor=white" alt="PyTorch 2.10">
  <img src="https://img.shields.io/badge/search-A*-E0823D" alt="A* search">
  <img src="https://img.shields.io/badge/best%20test%20accuracy-89.0%25-2E7D32" alt="Best test accuracy 89.0%">
  <img src="https://img.shields.io/badge/smoke%20tests-25%2F25-2E7D32" alt="25 of 25 smoke tests pass">
  <img src="https://img.shields.io/badge/dataset-not%20included-6B6B6B" alt="Dataset not included">
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#the-question">Question</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#data">Data</a> ·
  <a href="#results">Results</a> ·
  <a href="#what-did-not-work">What did not work</a> ·
  <a href="#run-it">Run it</a> ·
  <a href="#ai-use">AI use</a>
</p>

> [!IMPORTANT]
> Knowing where a letter sits on the monument helped more than a bigger model did. The order step added **7.5 to 9.4 points** of test accuracy to every reader, while an 18 times larger network showed no measurable gain.

## Demo

<p align="center">
  <img src="docs/demo.gif" alt="The demo fixing a column of five boxes, with two cases where the order step misses" width="100%">
</p>

The demo runs on validation columns only, with ConvNeXt-Tiny. It fixes a column of five (KHA A A A A becomes KHA HA RA VA A) and also shows two columns it gets wrong, where the real letters do not follow the usual order. [Full PyCharm recording](presentation/media/astar_demo.mp4) · [Slides (.pptx)](presentation/Project04_Reading_Bonji.pptx).

## The question

Bonji are Siddham seed syllables carved on Japanese gravestones and pagodas. A **gorintō**, the five part stone pagoda, carries one on each tier.

| Tier, top to bottom | Letter | Element | Shape |
|:---:|:---:|:---:|:---:|
| 5 | **KHA** | space | jewel |
| 4 | **HA** | wind | half moon |
| 3 | **RA** | fire | pyramid roof |
| 2 | **VA** | water | sphere |
| 1 | **A** | earth | cube |

In my earlier experiment a YOLO detector found only 49% of the bonji in held out photos, but read 90% of the ones it found (72 of 80). Finding and reading looked like two separate problems, and this project studies the second one:

> Given a box that a person drew around a bonji, which model best says which of the five it is? And does knowing the order of the tiers help?

## How it works

```mermaid
flowchart LR
    A([Photo]) --> B[Box drawn by a person]
    B --> C[Crop at 224 px]
    C --> D{{Image reader}}
    D --> E[Probability for each letter]
    E --> F[A* search over the column]
    F --> G([Labels])
```

<details open>
<summary><b>The four readers</b></summary>
<br>

| Reader | Parameters | Pretrained on | Role |
|---|---:|---|---|
| YOLO26n-cls | 1.5 M | ImageNet-1k | baseline |
| ResNet-50 | 23.5 M | ImageNet-1k | contender |
| ConvNeXt-Tiny | 27.8 M | ImageNet-1k | contender |
| ConvNeXt-Tiny 22k | 27.8 M | ImageNet-22k | one change follow up |

All four go through the same training loop: 30 epochs at 224 px with small tilt, zoom, colour and blur changes, and no mirror flips because they change a character's shape. The learning rate was chosen on validation only, and each final model was trained with 5 seeds.

</details>

<details>
<summary><b>The order step (A* search)</b></summary>
<br>

Boxes in a photo are grouped into columns by position alone. In each column A* searches for the set of labels with the lowest cost:

```math
\text{cost} = \sum_{\text{boxes}} -\log p(\text{label}) + \lambda \cdot (\text{neighbouring pairs out of order})
```

The estimate of the remaining cost is each remaining box's cheapest option, which never overestimates, so A* returns the best labelling. A test compares it with trying every labelling on 400 random columns. The value of λ was chosen on validation, and the strict order won.

</details>

## Data

| Split | Character crops | Monuments |
|---|---:|---:|
| Train | 328 | 31 |
| Validation | 83 | 8 |
| Test | 147 | 15 |

The split is by physical monument, so no stone appears in two splits. The test set is 21 unreleased photos from Okunoin and the Tokyo area. Every photo and annotation is my own fieldwork.

> [!NOTE]
> Access to the photos is restricted at the temples' request, so **the dataset and crops are not in this repository**. The slides show a few example photos. The code, the settings and the predictions for each crop are here.

## Results

Test accuracy, mean of 5 seeds on 147 crops:

| Reader | Reader alone | With the order | Gain (95% interval) |
|---|---:|---:|---:|
| YOLO26n-cls | 79.5% | 87.5% | +8.0 (4.6 to 10.8) |
| ResNet-50 | 78.9% | 86.4% | +7.5 (5.0 to 10.0) |
| **ConvNeXt-Tiny** | **80.7%** | **89.0%** | **+8.3 (5.4 to 10.9)** |
| ConvNeXt-Tiny 22k | 78.5% | 87.9% | +9.4 (5.6 to 12.2) |

The intervals come from resampling whole monuments.

<p align="center">
  <img src="results/order/fig_order.png" alt="Accuracy of each reader with and without the order step" width="85%">
</p>

<details>
<summary><b>Letter by letter</b> (ConvNeXt-Tiny)</summary>
<br>

| Letter | Reader alone | With the order |
|---|---:|---:|
| A | 100% | 100% |
| VA | 53% | 61% |
| RA | 84% | 88% |
| HA | 80% | 95% |
| KHA | 88% | 99% |

</details>

<details>
<summary><b>Confusion matrices</b></summary>
<br>
<img src="results/final/fig_confusion.png" alt="Confusion matrix for each reader" width="100%">
</details>

<details>
<summary><b>Readers alone, with intervals</b></summary>
<br>
<img src="results/final/fig_accuracy.png" alt="Test accuracy of the four readers with 95% intervals" width="85%">
</details>

<details>
<summary><b>By character size</b></summary>
<br>
<img src="results/final/fig_by_size.png" alt="Test accuracy by character size" width="85%">
</details>

## What did not work

- **Bigger models.** The four readers cannot be told apart on 147 test crops, even though the largest has 18 times the parameters of the baseline.
- **More pretraining.** ImageNet-22k did no better than ImageNet-1k.
- **VA.** It stayed the hardest letter, at 53 to 59% alone and about 61% with the order.
- **A learning rate of 0.003.** It was too high for ConvNeXt, which collapsed to giving one answer every time in three of its four runs.

> [!WARNING]
> The order step can turn a right answer wrong, and it relies on having every box in a column. With a real detector, a missed box would break the column apart and the gain would be smaller.

## Run it

<details>
<summary><b>Setup and commands</b></summary>
<br>

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

The scripts need the crops in `data/` and the source files listed in `config/paths.json`, which are not public.

| Step | Command |
|---|---|
| Smoke tests | `.venv/bin/python tests/smoke_tests.py` |
| Cut the crops | `.venv/bin/python src/make_crops.py` |
| Choose learning rates on validation | `.venv/bin/python src/tune.py` |
| Final runs, 5 seeds | `.venv/bin/python src/final_runs.py` |
| Evaluate on test | `.venv/bin/python src/evaluate.py` |
| Order step, choose on validation | `.venv/bin/python src/order.py val` |
| Order step, test once | `.venv/bin/python src/order.py test` |
| Demo on validation columns | `.venv/bin/python src/demo_order.py` |

Everything was trained on a MacBook Air (M1, 8 GB). The same steps are saved as PyCharm run buttons in `.idea/runConfigurations/`.

</details>

<details>
<summary><b>Project layout</b></summary>
<br>

```text
Project04_FINAL/
├── src/             training, evaluation and the order step
├── tests/           25 checks on the data, models and evaluation
├── results/         tables, charts, logs and predictions for each crop
├── config/          paths to the inputs
├── docs/            banner and demo for this page
├── presentation/    slides, slide builder and demo recording
├── poster/          poster source and charts
├── PROJECT_PLAN.md  the plan
└── RESEARCH_LOG.md  dated record of how the question changed
```

</details>

## Research trail

[RESEARCH_LOG.md](RESEARCH_LOG.md) records how the question changed, from telling bonji apart from other marks to reading them, with the decisions made along the way. [PROJECT_PLAN.md](PROJECT_PLAN.md) has the rules I set before looking at test results.

## AI use

I used Claude (Anthropic), through Claude Code, to write and run code with me, look for datasets and draft the research log. The decisions were mine.

<p align="right"><a href="#top">Back to top ↑</a></p>
