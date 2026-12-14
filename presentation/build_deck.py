"""Builds presentation/Project04_Reading_Bonji.pptx in the style of my Project 2 and 3 decks:
orange title slide, white content slides with centred orange titles, Arial body text.
Run: .venv/bin/python presentation/build_deck.py"""
import re
from pathlib import Path

from pptx_lite import Deck, para, run

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation/Project04_Reading_Bonji.pptx"
OR, INK, MUTED, TINT, GREY, GREY2, WHITE = "F46524", "1F1F1F", "595959", "FFF1E8", "F6F6F6", "DEDEDE", "FFFFFF"
HF, BF, MONO = "Helvetica Neue", "Arial", "Courier New"

deck = Deck("Reading Bonji on Stone", [("dk1", "1F1F1F"), ("lt1", "FFFFFF"), ("dk2", "1F1F1F"), ("lt2", "F6F6F6"),
                                       ("accent1", OR), ("accent2", "FFF1E8"), ("accent3", "595959"), ("accent4", "DEDEDE"),
                                       ("accent5", "2B2B2B"), ("accent6", "A9B7C6"), ("hlink", OR), ("folHlink", "B44A1A")])


def R(t, size=20, color=INK, bold=False, italic=False, font=BF):
    return run(t, size, color, bold, italic, font)


RUBRIC = {1: "Curiosity and evolution of the question", 2: "Understanding of AI/ML concepts", 3: "Technical implementation",
          4: "Data, experimentation and evaluation", 6: "Originality and scope", 7: "Documentation and AI-use disclosure"}


def title(s, text, rub=None):
    s.text(0.5, 0.28, 9.0, 0.7, [para([R(text, 30, OR, font=HF)], align="ctr", size=30)], anchor="ctr", name="Title")


def bullets(s, x, y, w, h, items, size=20, after=8, color=INK):
    s.text(x, y, w, h, [para([R(t, size, color)] if isinstance(t, str) else t, bullet=True, after=after, size=size)
                        for t in items], name="Bullets")


def lines(s, x, y, w, h, items, align="l", fill_color=None, anchor="t", inset=0.0, geom="rect", line_color=None):
    """items: list of (text, size, color, bold, italic) or list-of-runs."""
    ps = []
    for it in items:
        if isinstance(it, list):
            ps.append(para(it, align=align, after=4, size=18))
        else:
            t, size, color, bold, italic = (list(it) + [INK, False, False])[:5] if len(it) < 5 else it
            ps.append(para([R(t, size, color, bold, italic)], align=align, after=4, size=size))
    s.text(x, y, w, h, ps, fill_color=fill_color, anchor=anchor, inset=inset, geom=geom, line_color=line_color)


def orange_slide(big, small=None, notes=""):
    s = deck.slide(OR)
    s.rect(0.45, 0.4, 9.1, 0.025, WHITE)
    s.rect(0.45, 5.82, 9.1, 0.025, WHITE)
    s.notes = notes
    return s


# ---------------------------------------------------------------- 1 title
s = orange_slide(None)
s.text(0.5, 1.0, 9.0, 1.6, [para([R("Project #4", 36, WHITE, font=HF)], align="ctr", after=4, size=36),
                            para([R("Reading Bonji on Stone", 36, WHITE, font=HF)], align="ctr", size=36)], anchor="ctr")
s.text(0.5, 2.85, 9.0, 0.6, [para([R("Does a bigger model help, or knowing where each letter sits?", 20, WHITE)],
                                  align="ctr", size=20)], anchor="ctr")
s.text(0.5, 3.75, 9.0, 1.0, [para([R("Ganapathi Pamula", 18, WHITE)], align="ctr", after=6, size=18),
                             para([R("Durham Academy, North Carolina, USA", 18, WHITE)], align="ctr", size=18)])
s.notes = """This is a continuation of what I did in Project 2, which was spotting bonji in a given photo. This time I looked at the other half: once a bonji has been found, can a computer tell which letter it is?

I tried four pretrained models for recognition. Then I tried something that isn't a model at all: the order the letters are carved in on a gorintō, which is the context around each letter. That order added about 8 points to every model. A model 18 times bigger added nothing I could measure."""

# ---------------------------------------------------------------- 2 where I left off
s = deck.slide()
title(s, "Where I Left Off", 1)
cards = [("78.8%", "Project 2: telling single bonji apart from other Japanese writing"),
         ("20 / 194", "Project 2: bonji that Faster R-CNN found in full test photos"),
         ("72 / 80", "SPIE paper: of the bonji YOLO found, how many it read right")]
for k, (big, lab) in enumerate(cards):
    x = 0.5 + k * 3.1
    s.text(x, 1.3, 2.8, 2.5, [para([R(big, 40, OR, font=HF)], align="ctr", after=10, size=40),
                              para([R(lab, 16, INK)], align="ctr", size=16)], fill_color=TINT, anchor="ctr", inset=0.18)
s.text(0.6, 4.15, 8.8, 1.4, [para([R("Finding bonji is the hard part.", 20, INK)], align="ctr", after=6, size=20),
                             para([R("This project: how well can a model read a bonji that’s already been found?", 20, OR)],
                                  align="ctr", size=20)])
s.notes = """You saw Project 2, so here's a quick recap of the numbers. I compared two methods. My HOG classifier told single bonji apart from other Japanese writing with 78.8 percent balanced accuracy. But Faster R-CNN, which had to find the bonji in full photos, only found 20 of the 194 in my test photos.

After that I did further work for my SPIE Photonics West paper, which I'll be presenting in San Francisco in February. I switched to YOLO, which finds and labels objects in one pass, and cut it down to the five gorintō letters. On 21 new test photos it found about half the bonji. Of the 80 it found, it read 72 right, which is 90 percent.

Finding bonji was the bottleneck. But that 90 percent only covers the bonji YOLO managed to find, and I suspected those were the easy ones. It says nothing about the half it missed. So I wanted to test reading on its own: give a model every bonji, using my own boxes, and count how many it reads right. Then I wanted to see if I could push that number higher, either with a bigger model or by using the context on the monument."""

# ---------------------------------------------------------------- 3 question evolution
s = deck.slide()
title(s, "New questions from October", 1)
steps = [("October · Project 2", "Can a computer tell bonji from other writing?", "Yes for single characters, but it barely found them in photos", TINT, INK),
         ("November · SPIE paper", "Is the hard part finding the bonji or reading it?", "Finding. Half were missed in my sample, but 90% of the found ones were read right", TINT, INK),
         ("December · First idea", "Would old cursive Japanese or Brahmi script knowledge help a model read bonji?", "No, Brahmi script knowledge is for modern Indic scripts. In Japan, there isn’t an isolated dataset of writing on old stones.", GREY, INK),
         ("December · Final question", "Which model reads a found bonji best, and does using context help more than a bigger model?", "This project", OR, WHITE)]
for k, (when, q, res, fc, tc) in enumerate(steps):
    x, y = 0.5 + (k % 2) * 4.6, 1.1 + (k // 2) * 2.4
    lab_c = WHITE if fc == OR else OR
    s.text(x, y, 4.4, 2.25, [para([R(f"{k + 1}  {when}", 15, lab_c, True)], after=6, size=15),
                             para([R(q, 18, tc)], after=6, size=18),
                             para([R(res, 15, tc if fc == OR else MUTED, italic=True)], size=15)],
           fill_color=fc, inset=0.18)
s.notes = """In October, Project 2 examined whether a computer can tell bonji from other writing. On single characters it could. In full photos it barely found them.

In November, for SPIE, I wanted to find out which part is harder, finding or reading. It was finding. Half the bonji were missed in my sample data, but 90 percent of the found ones were read right.

When I started this project in early December, my initial idea was to give a model knowledge from related scripts: old cursive Japanese, or Brahmi, the Indic script family bonji comes from. I dropped that. I'll talk more about it on the next slide.

What I actually ended up testing was this: when given a bonji that's already been found, which model reads it best? And does taking the context into account help more than a bigger model?"""

# ---------------------------------------------------------------- 4 ideas dropped
s = deck.slide()
title(s, "Ideas I Dropped, and Why", (1, 6))
rows = [("Cursive Japanese (kuzushiji)", "Mostly scanned books. Stone writing is buried in huge general datasets, and bonji are rarely photographed"),
        ("Brahmi stone inscriptions", "Different letter shapes, and carved much shallower and smaller than bonji"),
        ("Detection (finding bonji)", "Set aside: the model gets my boxes, so I test reading and nothing else")]
for k, (h, t) in enumerate(rows):
    y = 1.3 + k * 1.45
    s.text(0.5, y, 9.0, 1.2, [para([R(h + ":  ", 18, OR, True), R(t, 18, INK)], size=18)], fill_color=GREY, anchor="ctr", inset=0.18)
s.notes = """Here are some ideas I had but dropped:

For cursive Japanese, kuzushiji, the public datasets are mostly scanned books. Nothing carved in stone.

General Japanese text readers can often read old stone writing, but only because they're trained on huge datasets of every kind of Japanese writing. The stone examples are mixed in with everything else, and pulling them out would be very hard. Even if someone did, it wouldn't help much with bonji. Bonji sit in religious places that are hard to photograph for a dataset. That's the whole reason I'm doing this project with the temples, so the data is grounded, and it's why that data doesn't exist yet.

Brahmi stone inscriptions didn't work for two reasons. Old Brahmi letters look very different from bonji. There are datasets of South Indian stone inscriptions from around 1,200 years ago, which at first glance seem like a similar problem and have been worked on by some South Indian universities. But those letters are carved much shallower and much smaller than Japanese bonji, meaning they wouldn't be of much help. They do share the same linguistic core as bonji, but that doesn't help OCR when the letters look so different.

I also set detection aside for this project. I'm using a dataset I annotated myself, with every bonji's position and reading marked. The model gets my boxes but never my labels, so I'm testing reading and nothing else."""

# ---------------------------------------------------------------- 5 gorinto
s = deck.slide()
title(s, "Reminder: The Gorintō Order", 2)
bullets(s, 0.5, 1.3, 5.3, 4.4, ["The same five letters from Project 2",
                                [R("Top to bottom: ", 20), R("KHA", 20, OR, True), R(" space, ", 20), R("HA", 20, OR, True),
                                 R(" wind, ", 20), R("RA", 20, OR, True), R(" fire, ", 20), R("VA", 20, OR, True),
                                 R(" water, ", 20), R("A", 20, OR, True), R(" earth", 20)],
                                "On a gorintō the order never changes",
                                "A person reading the stone uses the order. A model that sees one crop at a time never sees it"],
        size=20, after=16)
s.image(str(ROOT / "poster/figs/gorinto_tiers.jpg"), 6.0, 1.05, 3.5, 4.95,
        descr="A gorintō at Okunoin with its five bonji boxed and labelled: KHA space, HA wind, RA fire, VA water, A earth, from top to bottom")
s.notes = """We're working with the same five letters you saw in Project 2. What we're using this time is the order: KHA at the top, then HA, RA, VA, and A at the bottom, every time. On wood it's often in the reverse order, but it's still in an order. This gorintō is at Okunoin, Koyasan, in Wakayama Prefecture.

People who can read gorintō use that order without thinking, but a computer doesn't. My models look at one crop at a time, so they never see it."""

# ---------------------------------------------------------------- 6 task
s = deck.slide()
title(s, "The Task: Which Bonji Is This?", 4)
s.image(str(ROOT / "poster/figs/annotation_examples.jpg"), 0.4, 1.1, 6.1, 4.01,
        descr="Two annotated photos: a Zentsūji pillar and an Okunoin gorintō, each bonji boxed and colour-coded by letter")
s.text(0.4, 5.2, 6.1, 0.35, [para([R("My boxes: each colour is one of the five letters", 12, MUTED)], align="ctr", size=12)])
for k, (n, lab, c) in enumerate([("328", "training crops", INK), ("83", "validation crops", INK), ("147", "test crops", OR)]):
    s.text(6.85, 1.3 + k * 1.35, 2.75, 1.1, [para([R(n, 36, c, font=HF)], after=0, size=36),
                                             para([R(lab, 16, MUTED)], size=16)])
s.notes = """I start from the boxes I drew around each bonji. The code cuts each box out of the full-size phone photo with a little extra stone around it, 10 percent on each side. It cuts a square, because the models take square images, and squashing a tall box into a square would stretch the letter out of shape. That square is a crop. The model sees one crop and picks one of the five letters.

These are the same boxes and the same split as my SPIE experiment. The difference is that in SPIE, YOLO had to find the bonji and read them. Here the model only reads. There are 328 crops to train on, 83 for validation, which is where I choose settings like how fast the model learns, and 147 for the final test. I'll explain those three groups in a couple of slides.

I split by monument, not by crop, so no stone has letters in two groups. Otherwise, if one gorintō had letters in training and in test, the model could recognise that stone, its colour, moss and lighting, and get the letter right without really reading it. The score would look better than it really is. The test photos are 21 pictures I took in July 2026 and haven't released. They're from Okunoin, a sacred area in Wakayama Prefecture with Japan's largest concentration of bonji, and from around Tokyo."""

# ---------------------------------------------------------------- 7 why these methods fit
s = deck.slide()
title(s, "Why These Methods Fit", 2)
fit = ["Only 328 training crops, so every model starts pretrained",
       "Labelling a whole column of bonji at once is a search, and A* is guaranteed to find the best labelling",
       "Letters on one stone share the same light, weathering and carver, so I split and resample by monument"]
assume = ["Columns follow the gorintō order (97% of neighbouring training pairs do)",
          "The bonji are already found (my boxes, not a detector’s)",
          "15 test monuments say something about new ones"]
for k, (h, items, fc) in enumerate([("Why they fit", fit, TINT), ("What they assume", assume, GREY)]):
    x = 0.5 + k * 4.6
    s.text(x, 1.2, 4.4, 4.5, [para([R(h, 22, OR, font=HF)], after=12, size=22)] +
           [para([R(t, 17)], bullet=True, after=10, size=17) for t in items], fill_color=fc, inset=0.22)
s.notes = """328 training crops is far too few to train a big network from scratch. So every model starts pretrained on ImageNet, a big collection of everyday photos, and I fine-tune it on bonji. At first I thought bonji were too unusual for everyday photos to help, which is why my first idea was pretraining on related scripts. But the early layers of a model learn simple things like edges, curves and strokes, and those are useful for carved letters too. Not to mention, ImageNet has text in a wide range of settings, and bonji are found in many settings too.

The order step labels a whole column at once: the bonji stacked top to bottom on one face of a monument, like the five on a gorintō. Every box could be any of five letters, so a column of five already has 3,125 possible labellings. Picking the best one is called a search.

Each labelling gets a cost, and the cheapest is the best. The cost goes up when the model wasn't confident about a letter, and it goes up a lot when two neighbours break the gorintō order. So the cheapest labelling is the one that agrees best with both the model and the order. Since most gorintō follow the order, the right labelling usually has no order penalty at all, so its cost stays low.

A* finds it without checking every option. It always works on whichever option looks cheapest so far, using a guess for what the rest will cost. My guess never overestimates, so A* can't skip past the real cheapest answer: anything it skipped would cost at least as much as what it found.

Letters on one stone were photographed in the same light, weathered the same way and were cut by the same carver. So they aren't independent: if a model reads one letter on a stone well, it probably reads the others well too. That's why I split and resample by whole monuments, so the test really measures new stones in new settings.

On the right are the assumptions my method relies on. If one of them is wrong, the results mean less. The order step assumes columns really follow the gorintō order. On the training data, 97 percent of neighbouring pairs do. Everything here assumes the bonji was already found. And the test assumes 15 monuments can tell me something about new ones. I come back to all three in limitations.

Same data rules as Project 2: the test photos are unreleased, and no photos or crops go in the public repo. The temples I work with worry about their photos being copied in bulk, so I kept them private and won't upload them."""

# ---------------------------------------------------------------- 8 four readers
s = deck.slide()
title(s, "Four Readers, Same Crops", 3)
rows = [["Model", "Library", "Parameters", "Pretrained on"],
        ["YOLO26n-cls (baseline)", "Ultralytics", "1.5 M", "ImageNet-1k"],
        ["ResNet-50", "torchvision", "23.5 M", "ImageNet-1k"],
        ["ConvNeXt-Tiny", "timm", "27.8 M", "ImageNet-1k"],
        ["ConvNeXt-Tiny", "timm", "27.8 M", "ImageNet-22k (14 M)"]]
s.table(0.6, 1.2, [2.75, 1.4, 1.65, 3.0], 0.5, rows, size=16, font=BF, header_fill=OR, align={2: "r"})
s.text(0.6, 4.0, 4.3, 1.0, [para([R("Parameters: ", 15, OR, True), R("the numbers a model adjusts while it learns", 15)], size=15)],
       fill_color=GREY, anchor="ctr", inset=0.15)
s.text(5.1, 4.0, 4.3, 1.0, [para([R("Pretrained: ", 15, OR, True), R("learned edges and shapes from millions of everyday photos first", 15)], size=15)],
       fill_color=GREY, anchor="ctr", inset=0.15)
s.text(0.5, 5.25, 9.0, 0.6, [para([R("All four: every layer trained, 30 passes over the crops (epochs), 224 px images, no mirror flips", 15, OR)],
                                  align="ctr", size=15)])
s.notes = """Parameters are the numbers a model adjusts while it learns. Most of them are weights. If you think about it, a letter is really just a series of curves and strokes. The weights decide which curves and strokes the model looks for, and how much each one points toward each letter. A model with more parameters is bigger, with more room to store patterns.

YOLO26n-cls is my baseline. It's the classification version of the YOLO I used for SPIE: instead of finding boxes in a photo, it gives one label to the whole crop. It's tiny, 1.5 million parameters. Being that small makes it fast, and light enough to run on a phone. So if it reads as well as the bigger models, it's the one you'd actually want to use. ResNet-50 is the classic one, 23.5 million. ConvNeXt-Tiny is newer, 27.8 million, and borrows design ideas from transformers, the kind of model behind ChatGPT or Claude, which weigh up context. The last row is the same ConvNeXt pretrained on ImageNet-22k, about 14 million photos instead of about 1 million. That's the only difference, so it shows whether more pretraining helps.

Pretrained means the model already learned edges and curves from everyday photos. Fine-tuning means I keep training every layer on my own crops.

Everything else matches: same crops, same training loop, 30 epochs, meaning 30 passes through all the training crops, and 224-pixel images. To give the models more practice, each training crop gets small random changes every time it's shown: a slight zoom, a tilt of up to 10 degrees, different brightness. A common change is flipping the image like a mirror. A flipped cat is still a cat, but a flipped bonji isn't a real letter anymore, so I left that one out."""

# ---------------------------------------------------------------- 9 fair test
s = deck.slide()
title(s, "Keeping the Test Fair", 4)
bullets(s, 0.5, 1.1, 9.0, 1.0, ["Split by monument: no stone appears in two groups",
                                "Each final model trained 5 times, then averaged"], size=18, after=4)
boxes = [(0.5, 3.9, "Training: 328", "Studying: the model learns from these", TINT, INK, MUTED),
         (4.55, 2.4, "Validation: 83", "Practice tests: pick the settings", GREY, INK, MUTED),
         (7.1, 2.4, "Test: 147", "Final exam: scored once, at the very end", OR, WHITE, OR)]
for x, w, head, cap, fc, tc, cc in boxes:
    s.text(x, 2.3, w, 1.0, [para([R(head, 20, tc)], align="ctr", size=20)], fill_color=fc, anchor="ctr")
    s.text(x, 3.4, w, 0.9, [para([R(cap, 15, cc)], align="ctr", size=15)])
s.text(0.5, 4.55, 4.4, 1.1, [para([R("Error bars: how much a score could change with different monuments", 16)], align="ctr", size=16)],
       fill_color=GREY, anchor="ctr", inset=0.15)
s.text(5.1, 4.55, 4.4, 1.1, [para([R("25 smoke tests: quick checks that no stone leaks between groups", 16)], align="ctr", size=16)],
       fill_color=GREY, anchor="ctr", inset=0.15)
s.notes = """Think of it like a class. The 328 training crops are the studying: the model looks at a crop, guesses, sees the right answer, and adjusts a little.

The 83 validation crops are practice tests. I use them to choose settings, mainly the learning rate, which is how much the model changes after each mistake. Too small and it learns very slowly. Too big and it overshoots and never settles. There's no way to know the right number in advance, so I tried several, the same ones for every model, and kept whichever did best on the practice tests.

The 147 test crops are the final exam. The models only see them once, after every choice is made. If I picked settings using the final exam, I'd be choosing whatever happened to work on those exact crops, and the score would look better than it really is.

Training also involves some luck, like what order the crops are shuffled in, so the same model trained twice can score a little differently. I trained each final model five times with the luck shuffled differently each time, and I report the average. The number that sets the luck is called a seed, so you'll see "5 seeds" on the results slides.

The error bars show how much a score could change if I'd photographed different monuments. I only have 15 test monuments, so I make up new test sets from them: pick 15 at random, where the same monument can come up twice, and score that set. I do that 10,000 times, and the middle 95 percent of those scores is the error bar. This is called the bootstrap. I pick whole monuments, not single crops, because letters on one stone go together.

Before I trusted any number as authoritative, I wrote 25 smoke tests. A smoke test is a quick automatic check that nothing is obviously broken, and programmers write them all the time. Mine check that no monument, photo or near-identical crop shows up in two groups, that every model really starts from its pretrained version, and that the scoring code gets the right answer on made-up predictions where I already know the answer."""

# ---------------------------------------------------------------- 10 iteration
s = deck.slide()
title(s, "Iteration: Was My Search Wide Enough?", 4)
bullets(s, 0.5, 1.2, 4.9, 3.9, ["YOLO’s best learning rate was the largest one I tried",
                                "So I added 0.003 for all four models, on validation only",
                                "0.003 was too high: some ConvNeXt runs gave one answer for everything (24%)",
                                "No model’s best setting changed"], size=18, after=12)
s.text(5.7, 1.2, 3.9, 0.4, [para([R("YOLO validation accuracy", 15, MUTED)], size=15)])
vals = [("0.0001", 81.9), ("0.0003", 86.7), ("0.001", 91.6), ("0.003", 88.6)]
for k, (lr, v) in enumerate(vals):
    y = 1.75 + k * 0.72
    s.text(5.7, y, 0.95, 0.5, [para([R(lr, 15, INK)], align="r", size=15)], anchor="ctr")
    bw = (v / 100) * 2.2
    s.rect(6.75, y + 0.06, bw, 0.38, OR if lr == "0.001" else GREY2)
    s.text(6.8 + bw, y, 0.9, 0.5, [para([R(f"{v:.1f}%", 15, OR if lr == "0.001" else INK, lr == "0.001")], size=15)], anchor="ctr")
s.text(5.7, 4.65, 3.9, 0.5, [para([R("0.001 is still the best", 15, OR)], size=15)])
s.notes = """After tuning, YOLO's best learning rate was the biggest one I'd tried, which is a warning sign, because its real best could be even higher, and then the comparison would be unfair to YOLO.

So I added a learning rate of 0.003 for all four models, still on validation only. A learning rate is just a multiplier on each adjustment, so it has no unit. 0.003 turned out to be too high: YOLO's validation accuracy dropped from 91.6 to 88.6 percent, and in three of the four ConvNeXt runs the model gave the same letter for every crop, which scores 24 percent. Turns out, 0.001 really was the peak, and no model's best setting changed."""

# ---------------------------------------------------------------- 11 result 1: tie
s = deck.slide()
title(s, "Results: Bigger Models Didn’t Read Better", 4)
models = [("YOLO26n-cls", "1.5 M", 79.5, 70.3, 89.8), ("ResNet-50", "23.5 M", 78.9, 71.7, 87.1),
          ("ConvNeXt-T", "27.8 M", 80.7, 74.1, 88.7), ("ConvNeXt-T", "27.8 M · 22k", 78.5, 71.6, 87.0)]
base, scale = 4.75, 3.2 / 100
s.line(0.55, base, 5.75, base, "8C8C8C", 1)
for k, (m, p, v, lo, hi) in enumerate(models):
    cx = 1.05 + k * 1.3
    s.rect(cx - 0.4, base - v * scale, 0.8, v * scale, OR if k == 2 else GREY2)
    s.text(cx - 0.6, base - 0.55, 1.2, 0.4, [para([R(f"{v:.1f}%", 15, WHITE if k == 2 else INK, True)], align="ctr", size=15)])
    s.line(cx, base - hi * scale, cx, base - lo * scale, INK, 1.25)
    s.line(cx - 0.1, base - hi * scale, cx + 0.1, base - hi * scale, INK, 1.25)
    s.line(cx - 0.1, base - lo * scale, cx + 0.1, base - lo * scale, INK, 1.25)
    s.text(cx - 0.65, base + 0.05, 1.3, 0.65, [para([R(m, 13, INK)], align="ctr", size=13), para([R(p, 12, MUTED)], align="ctr", size=12)])
s.text(0.55, 1.05, 5.2, 0.4, [para([R("Test accuracy, mean of 5 seeds, with 95% intervals", 13, MUTED)], size=13)])
s.text(6.15, 1.2, 3.4, 1.4, [para([R("+1.2", 40, OR, font=HF)], after=0, size=40),
                             para([R("points, ConvNeXt over YOLO (−3.3 to +5.6)", 15)], size=15)])
s.text(6.15, 2.75, 3.4, 1.4, [para([R("−2.2", 40, INK, font=HF)], after=0, size=40),
                              para([R("points from ImageNet-22k pretraining (−4.7 to +0.2)", 15)], size=15)])
s.text(6.15, 4.2, 3.4, 0.8, [para([R("Every interval crosses 0, so it’s a tie", 17, INK, True)], size=17)])
s.text(0.5, 5.45, 9.0, 0.5, [para([R("A negative result. My guess: 328 training crops is too few for a bigger model to pay off", 15, OR)],
                                  align="ctr", size=15)])
s.notes = """The first result is a negative one: all four readers land between 79 and 81 percent on the test set. ConvNeXt-Tiny is highest at 80.7, but the black lines, which are the 95 percent intervals, almost completely overlap.

The fairer comparison is the difference between two models on the same monuments. ConvNeXt minus YOLO is plus 1.2 points, somewhere between minus 3.3 and plus 5.6, and since that range includes zero, I can't say ConvNeXt is better. The ImageNet-22k version came out 2.2 points lower, which isn't significant either.

So a model with 18 times the parameters didn't beat the tiny baseline, and my guess is that 328 training crops just isn't enough for the extra size to matter.

On validation the models scored 89 to 93 percent, but on the test only about 80, because the test monuments are new stones in new light that the models had never seen."""

# ---------------------------------------------------------------- 12 where they fail
s = deck.slide()
title(s, "Where the Readers Go Wrong", 4)
cm = [[100, 0, 0, 0, 0], [17, 53, 6, 4, 19], [4, 8, 84, 1, 3], [1, 7, 2, 80, 11], [9, 1, 1, 1, 88]]
L = ["A", "VA", "RA", "HA", "KHA"]


def shade(v):
    f = v / 100
    r0, g0, b0 = 0xFF, 0xF1, 0xE8
    r1, g1, b1 = 0xF4, 0x65, 0x24
    return "%02X%02X%02X" % (round(r0 + (r1 - r0) * f), round(g0 + (g1 - g0) * f), round(b0 + (b1 - b0) * f))


rows = [["true \\ read"] + L] + [[L[i]] + [f"{v}%" for v in cm[i]] for i in range(5)]
fills = {(i + 1, j + 1): shade(cm[i][j]) for i in range(5) for j in range(5)}
colors = {}
for i in range(5):
    for j in range(5):
        if cm[i][j] >= 60:
            rows[i + 1][j + 1] = (rows[i + 1][j + 1], WHITE)
s.table(0.45, 1.2, [1.0] + [0.8] * 5, 0.52, rows, size=15, font=BF, header_fill=GREY, header_color=INK,
        cell_fills=fills, bold_cells={(i, 0) for i in range(1, 6)}, align={k: "ctr" for k in range(1, 6)})
s.text(0.45, 4.75, 5.0, 0.7, [para([R("ConvNeXt-Tiny on the test set, 5 seeds. Rows: true letter. Columns: its answer.", 12, MUTED)], size=12)])
bullets(s, 5.75, 1.25, 3.85, 4.4, [[R("VA (", 18), R("\U000115AA", 20, font="Noto Sans Siddham").replace('<a:cs typeface="Noto Sans Siddham"/>', '<a:ea typeface="Noto Sans Siddham"/><a:cs typeface="Noto Sans Siddham"/><a:sym typeface="Noto Sans Siddham"/>'), R(") is hardest for every model: 53–59%", 18)],
                                  "VA is mistaken for KHA and A",
                                  "Very large crops (over 400 px) are worst: 59–69%",
                                  "Bonji the detector missed are harder to read too: 65–72% vs. 88–92%"], size=18, after=12)
s.notes = """This is ConvNeXt-Tiny's confusion matrix. Rows are the true letter and columns are what the model said, so the diagonal is the right answers. A is perfect, but VA is only about half right and gets called KHA or A, and every model has the same trouble with VA.

The biggest crops, over 400 pixels, are the worst for every model, and I saw the same thing with the detector for SPIE. It isn't because the models never saw big crops, since over a quarter of the training crops are that big. Only about 15 test crops are that size, and most of them come from just two gorintō at Okunoin, so it's probably more about those particular stones than about size. With so few crops, I can't say for sure.

I also checked the test bonji the SPIE detector missed, and they're harder to read too: 65 to 72 percent, against about 90 for the ones it found. So the hard cases are hard for both steps."""

# ---------------------------------------------------------------- 13 idea: order
s = deck.slide()
title(s, "Idea: Use the Monument’s Order", (2, 3))
flow = ["1. Group boxes into columns, by position only",
        "2. Score each labelling: the reader’s surprise, plus a penalty for breaking the order",
        "3. A* finds the labelling with the lowest score"]
for k, t in enumerate(flow):
    x = 0.5 + k * 3.1
    s.text(x, 1.15, 2.8, 1.25, [para([R(t, 15, INK)], align="ctr", size=15)], fill_color=TINT, anchor="ctr", inset=0.12)
    if k < 2:
        s.text(x + 2.8, 1.5, 0.3, 0.5, [para([R("→", 20, OR)], align="ctr", size=20)], anchor="ctr")
for k, (head, top, bot, ans, fc) in enumerate([("Reader alone", "top:  A 60%,  VA 30%", "bottom:  A 90%", "Answer:  A, A", GREY),
                                               ("With the order", "top:  VA", "bottom:  A", "Answer:  VA, A", TINT)]):
    x = 0.5 + k * 4.8
    s.rect(x, 2.7, 4.2, 2.45, fc)
    s.text(x + 0.2, 2.78, 3.8, 0.45, [para([R(head, 17, OR if k else INK, True)], size=17)])
    s.text(x + 0.35, 3.3, 3.5, 0.5, [para([R(top, 15)], size=15)], fill_color=WHITE, anchor="ctr", inset=0.1, line_color=GREY2)
    s.text(x + 0.35, 3.9, 3.5, 0.5, [para([R(bot, 15)], size=15)], fill_color=WHITE, anchor="ctr", inset=0.1, line_color=GREY2)
    s.text(x + 0.2, 4.5, 3.9, 0.55, [para([R(ans, 15, OR if k else INK, True)], size=15)], anchor="ctr")
s.text(4.7, 3.55, 0.6, 0.5, [para([R("→", 26, OR)], align="ctr", size=26)], anchor="ctr")
s.text(0.5, 5.35, 9.0, 0.6, [para([R("g is the cost so far. h is the cheapest the rest could cost. h never guesses too high, so A* finds the best labelling.", 14, OR)],
                                  align="ctr", size=14)])
s.notes = """This is the part that worked: instead of a bigger model, I let the monument's order correct the reader.

First, in each photo I group the boxes into columns using only where they sit, never the labels, because the labels are the answers. In the training set, 97 percent of neighbouring letters in these columns follow the gorintō order.

Second, every possible labelling of a column gets a cost. Part of it is how surprised the reader would be, which is minus the log of the probability it gave each letter, and the other part is a penalty for each neighbouring pair that breaks the order.

Third, A* finds the cheapest labelling. It's the same A* we learned in class: g is the cost so far, and h is the cheapest possible cost of the boxes left if you ignore the order. Because h ignores the penalty, it never guesses too high, and that's what guarantees the best answer.

In the example, the reader thinks the top box is A at 60 percent, maybe VA at 30, and the bottom box is A. That'd be A on top of A, which can't happen, at least in this context. The cheapest fix is to make the top one VA, the reader's second choice.

I picked the size of the penalty on validation, and the best setting was to always follow the order."""

# ---------------------------------------------------------------- 14 code
s = deck.slide()
title(s, "Code Walkthrough: A* in order.py", 3)
src = (ROOT / "src/order.py").read_text().splitlines()
start = next(i for i, l in enumerate(src) if l.startswith("def astar"))
code = [(start + 1 + k, src[start + k]) for k in range(25) if '"""' not in src[start + k] and "raise RuntimeError" not in src[start + k]]
KW = r"\b(?:def|for|in|if|while|return|continue|None|not|and|or)\b"
s.rect(0.5, 1.05, 9.0, 4.6, "2B2B2B")
s.text(0.6, 1.1, 8.8, 0.3, [para([R("src/order.py  ·  astar(): finds the cheapest labelling for one column", 11, "A9B7C6", font=MONO)], size=11)])
ps = []
for num, l in code:
    parts = [R(f"{num:>3}  ", 10, "606366", font=MONO)]
    body, comment = l.split("  #", 1)[0].rstrip(), None
    for tok in re.split(f"({KW})", body):
        if not tok or tok in ("def", "for", "in", "if", "while", "return", "continue", "None", "not", "and", "or") and False:
            continue
        if re.fullmatch(KW, tok or ""):
            parts.append(R(tok, 10, "CC7832", font=MONO))
        elif tok:
            parts.append(R(tok, 10, "A9B7C6", font=MONO))
    if comment is not None:
        parts.append(R("#" + comment, 11, "7F9F6F", font=MONO))
    ps.append(para(parts, size=10, line=0.98))
s.text(0.6, 1.4, 8.8, 4.2, ps)
s.text(0.5, 5.72, 9.0, 0.45, [para([R("Checked against brute force (every possible labelling) on 400 random columns: same answer every time", 14)],
                                   align="ctr", size=14)])
s.notes = """This is the A* function from order.py. probs holds the reader's probabilities for each box in a column, top to bottom.

Line 86 turns each probability into a surprise, minus the log. Lines 87 to 89 build h: for each position, the cheapest possible cost of everything after it. The heap holds partial labellings sorted by f, which is g plus h, so the most promising one always comes out first.

In the loop, a labelling that covers every box is the answer. Otherwise I try all five letters for the next box. step_cost adds the penalty when a letter breaks the order, and the new labelling goes back on the heap.

One smoke test compares this with brute force, trying every labelling, on 400 random columns, and A* found the cheapest answer every time."""

# ---------------------------------------------------------------- 14c demo video
s = deck.slide()
title(s, "Demo: A* Running in PyCharm", 3)
s.video(str(ROOT / "presentation/media/astar_demo.mp4"), str(ROOT / "presentation/media/astar_demo_poster.png"), 0.8, 1.05, 8.4, 4.74,
        descr="Screen recording of PyCharm running src/demo_order.py: three validation columns before and after the order step, then validation accuracy 92.5% to 94.0%")
s.text(0.5, 5.85, 9.0, 0.35, [para([R("Run button 6: ConvNeXt-Tiny on validation columns only. Click the video to play.", 13, MUTED)], align="ctr", size=13)])
s.notes = """Here's the order step actually running in PyCharm. It's run button 6, and it only uses the validation set, so the test set stays untouched. It goes through every validation column where the order changed ConvNeXt's answer.

The second column is the best case: the reader said KHA, A, A, A, A, and with the order A* got all five right, checking only 15 states instead of all 3,125 possible labellings.

The other two are misses, and both happen when the real letters don't follow the gorintō order. In the first, the true letters are VA over VA, so A* couldn't fix it. In the third, the true letters are RA over KHA, so the reader was right and the order changed KHA to VA.

At the end, validation accuracy goes from 92.5 to 94.0 percent."""

# ---------------------------------------------------------------- 15 result 2
s = deck.slide()
title(s, "Results: Order Helped Every Model", 4)
pairs = [("YOLO26n-cls", 79.5, 87.5), ("ResNet-50", 78.9, 86.4), ("ConvNeXt-T", 80.7, 89.0), ("ConvNeXt 22k", 78.5, 87.9)]
s.line(0.55, base, 5.95, base, "8C8C8C", 1)
for k, (m, a, o) in enumerate(pairs):
    cx = 1.15 + k * 1.33
    s.rect(cx - 0.5, base - a * scale, 0.48, a * scale, GREY2)
    s.rect(cx + 0.02, base - o * scale, 0.48, o * scale, OR)
    s.text(cx - 0.6, base - a * scale - 0.36, 0.68, 0.34, [para([R(f"{a:.1f}", 13, INK)], align="ctr", size=13)])
    s.text(cx - 0.08, base - o * scale - 0.36, 0.68, 0.34, [para([R(f"{o:.1f}", 13, OR, True)], align="ctr", size=13)])
    s.text(cx - 0.65, base + 0.05, 1.3, 0.4, [para([R(m, 13)], align="ctr", size=13)])
s.rect(0.6, 1.15, 0.22, 0.22, GREY2)
s.text(0.9, 1.06, 1.8, 0.4, [para([R("Reader alone", 13)], size=13)], anchor="ctr")
s.rect(2.6, 1.15, 0.22, 0.22, OR)
s.text(2.9, 1.06, 2.6, 0.4, [para([R("With gorintō order (A*)", 13)], size=13)], anchor="ctr")
s.text(6.3, 1.15, 3.3, 1.45, [para([R("+8", 48, OR, font=HF)], after=0, size=48),
                              para([R("points for every model (intervals +4.6 to +12.2)", 15)], size=15)])
bullets(s, 6.3, 2.85, 3.3, 2.5, ["0 of 10,000 resamples got worse",
                                 "ConvNeXt-Tiny: fixed 63 labels, broke 2",
                                 "Top tiers gained most: KHA 88→99%, HA 80→95%"], size=16, after=8)
s.text(0.5, 5.45, 9.0, 0.5, [para([R("Test accuracy, mean of 5 seeds. I picked the penalty on validation, then ran the test once.", 13, MUTED)],
                                  align="ctr", size=13)])
s.notes = """The gray bars are each reader on its own, meaning the model reading one crop at a time, and the orange bars are the same reader with the A* order step added. Every model went up by 7.5 to 9.4 percentage points of test accuracy, and ConvNeXt-Tiny went from 80.7 to 89 percent.

This one isn't close. When I redo the bootstrap from earlier, making up 10,000 new test sets out of my 15 test monuments, the order step comes out ahead every single time, so every interval is above zero.

Across five seeds, it fixed 63 of ConvNeXt's labels and broke 2. KHA and HA at the top gained the most, because once the letters below them are settled, there's not much left they can be.

Surprisingly, knowing where a letter sat helped far more than a model 18 times bigger."""

# ---------------------------------------------------------------- 16 limitations
s = deck.slide()
title(s, "Limitations", 2)
lims = [("Human boxes", "A real detector misses bonji and breaks columns apart, so the gain will shrink"),
        ("Small test", "147 crops from 15 monuments, so every interval is about ±8 points"),
        ("Validation is easier", "89–93% on validation, 79–81% on test. New monuments are harder"),
        ("VA is still weak", "Only 61% right, even with the order")]
for k, (h, t) in enumerate(lims):
    x, y = 0.5 + (k % 2) * 4.6, 1.2 + (k // 2) * 2.2
    s.text(x, y, 4.4, 2.0, [para([R(h, 20, OR, font=HF)], after=8, size=20), para([R(t, 17)], size=17)], fill_color=GREY, inset=0.2)
s.notes = """The order step used my boxes, but a real detector misses about half the bonji, and a missing box breaks a column, so in a full system the gain will be smaller. Testing that is next.

The test is small, just 147 crops from 15 monuments, which is why the intervals are about plus or minus 8 points and why I can't separate the four models.

Validation was much easier than the test, so the validation numbers make these models look better on new places than they really are.

And VA is still only 61 percent right, even with the order, perhaps because its shape is easy to confuse with KHA and A."""

# ---------------------------------------------------------------- 17 A*, ML, RL
s = deck.slide()
title(s, "What A*, ML and RL Changed for Me", 1)
cols = [("A*", "Used in code: the order step",
         "A search from 1968 didn’t feel like AI to me. It learns nothing, yet it added 8 points to every model, and I can prove it finds the best answer."),
        ("Machine learning", "Used in code: all four readers",
         "A model is only as good as its data and its test. With 328 crops, 18× the parameters didn’t help, so most of my time went into making the test fair."),
        ("Reinforcement learning", "Not in this code: Project 3",
         "My ninja learned from rewards because it had no right answers. Bonji do have right answers, so labels made more sense. Now I check that first.")]
for k, (h, fact, mine) in enumerate(cols):
    x = 0.5 + k * 3.1
    s.text(x, 1.2, 2.8, 4.45, [para([R(h, 22, OR, font=HF)], align="ctr", after=6, size=22),
                               para([R(fact, 14, MUTED, italic=True)], align="ctr", after=14, size=14),
                               para([R(mine, 16)], size=16)], fill_color=TINT, inset=0.2)
s.notes = """A star changed what I think of as AI. Before this, AI to me meant training a bigger model, and a search algorithm from 1968 didn't really feel like AI. But the order step doesn't learn anything at all, and it still added 8 points to every model, more than any model upgrade did. And because its guess never overestimates, I can actually prove it finds the best answer, which I can't say about a neural network.

Machine learning taught me that a model is only as good as the data and the test you give it. With only 328 training crops, a model with 18 times the parameters didn't help, and I ended up spending more of my time making sure the test was fair than on the models themselves.

Reinforcement learning isn't in this project's code, but Project 3 changed how I chose the method. My ninja didn't have right answers to learn from, so it had to figure out what was good by trial and error, from rewards. Bonji do have right answers, because I labelled every one, so learning from labels made more sense here. Now when I start a problem, I first check whether I have right answers to learn from or only a score."""

# ---------------------------------------------------------------- 18 learned / next
s = deck.slide()
title(s, "What I Learned", (1, 6))
bullets(s, 0.5, 1.2, 5.2, 4.4, ["Knowing where a letter sits helped more (+8 points) than an 18× bigger model (about 0)",
                                "Most of the work was making the test fair",
                                [R("AI is like fire: it can burn, or it can cook food and keep you warm", 18, OR)],
                                "The future is uncertain but exciting. It could go really well or really badly, and no one can tell yet"], size=18, after=14)
s.text(6.0, 1.2, 3.5, 4.4, [para([R("Next", 22, OR, font=HF)], after=10, size=22),
                            para([R("Add the order step after the detector, for my SPIE Photonics West 2027 talk", 16)], bullet=True, after=10, size=16),
                            para([R("Fortify VA with sequence-based reading", 16)], bullet=True, after=10, size=16),
                            para([R("Continue working with temples and research institutions in Japan and here on this project and its implementation", 16)],
                                 bullet=True, size=16)], fill_color=TINT, inset=0.2)
s.notes = """Structure beat size here: a rule anyone who reads gorintō uses without thinking added 8 points, while a model 18 times bigger added nothing I could measure. And most of the work wasn't the models at all, it was making the test fair.

About AI's future: I think AI is really powerful, like fire. Fire can burn and kill, but it also boils food and keeps you warm. The future is uncertain but exciting. It could be really good or really bad, and no one can tell yet. In my own work I want to be on the warm side, using AI to help read and preserve bonji in a way the temples can trust.

Next, I want to add the order step after the detector for my SPIE talk, fortify VA with sequence-based reading, and keep working with temples and research institutions in Japan and here on this project and its implementation."""

# ---------------------------------------------------------------- 20 questions
s = orange_slide(None)
s.text(0.5, 2.3, 9.0, 1.2, [para([R("Questions?", 40, WHITE, font=HF)], align="ctr", size=40)], anchor="ctr")
s.notes = """Thanks! Any questions?

Be ready for:
Why not use the detector's own reading? It finds and reads at once, so a misread and a missed bonji get mixed together. With my boxes I test reading alone.
What's a parameter? A number the model adjusts while it learns. More parameters, bigger model.
What's pretraining? The model first learned shapes from millions of everyday photos, ImageNet, and then I fine-tuned it on bonji.
Why split by monument? Letters on one stone share the light, the stone and the carver. Splitting by crop would let the model cheat.
Why resample monuments in the bootstrap? Letters on one stone aren't independent, so resampling single crops would make the intervals too narrow.
How do you know A* found the best answer? h ignores the order penalty, so it can never be higher than the real remaining cost. I also checked it against brute force on 400 columns.
Couldn't you do it without A*? Yes, dynamic programming works for one column too. A* fits the problem, and it's what we learned in class.
Why is VA so hard? It gets confused with KHA and A. My guess is that VA sits on the round water stone, so it's often curved and in shadow.
Did you tune on the test set? No. Every choice came from validation, and the test was scored once, at the end."""

# ---------------------------------------------------------------- 14b online resources
s = deck.slide()
title(s, "Online Resources I Used", 7)
res = [("Libraries and their docs", ["PyTorch and torchvision: ResNet-50, IMAGENET1K_V2 weights",
                                     "timm (Hugging Face): convnext_tiny.fb_in1k and .fb_in22k",
                                     "Ultralytics: YOLO26n-cls"]),
       ("Papers behind the methods", ["He et al. 2016: ResNet",
                                      "Liu et al. 2022: ConvNeXt, “A ConvNet for the 2020s”",
                                      "Hart, Nilsson and Raphael 1968: A* search",
                                      "Efron 1979: the bootstrap"]),
       ("Looked at, then dropped", ["Kuzushiji datasets of cursive Japanese (book scans)",
                                   "Brahmi stone-inscription collections"])]
for k, (h, items) in enumerate(res):
    x = 0.5 + k * 3.1
    s.text(x, 1.2, 2.8, 4.1, [para([R(h, 18, OR, font=HF)], after=10, size=18)] +
           [para([R(t, 15)], bullet=True, after=8, size=15) for t in items], fill_color=TINT if k < 2 else GREY, inset=0.18)
s.notes = """These are the outside pieces the project stands on. Each library comes with the pretrained weights I fine-tuned: torchvision for ResNet-50, timm for both ConvNeXt models, Ultralytics for YOLO.

The papers are where the methods come from: ResNet, ConvNeXt, the original A* paper, and the bootstrap.

On the right is what I looked at and didn't use."""

# ---------------------------------------------------------------- 19 documentation / AI
s = deck.slide()
title(s, "Documentation and AI Use", 7)
tree = ["Project04_FINAL/", "  README.md", "  RESEARCH_LOG.md   dated log", "  PROJECT_PLAN.md", "  src/",
        "    make_crops  train_reader", "    tune  final_runs", "    evaluate  order", "  tests/smoke_tests.py", "  results/  tables, charts"]
s.text(0.5, 1.2, 4.0, 3.3, [para([R(t, 13, INK, font=MONO)], size=13, line=1.05) for t in tree], fill_color=GREY, inset=0.2)
bullets(s, 4.8, 1.15, 4.75, 4.1, ["Claude (Anthropic), in Claude Code, wrote and ran code with me, looked for datasets and drafted the log",
                                  "I chose the question, dropped Brahmi and detection, kept YOLO as the baseline, added the 22k model and the wider search",
                                  "All photos and annotations are mine",
                                  "Libraries: PyTorch, torchvision, timm, Ultralytics, with ImageNet weights"], size=15, after=8)
s.text(0.5, 5.35, 9.0, 0.5, [para([R("github.com/gspamula/Project04_FINAL", 16, OR)], align="ctr", size=16)])
s.notes = """Everything is in the GitHub repo. The README covers the question, how to run it, the methods and the results. RESEARCH_LOG.md is my dated research trail: every AI conversation summarized, with the decisions I made.

I used Claude, Anthropic's AI assistant, through Claude Code. It wrote and ran code with me, searched for datasets and related work, and drafted the log entries. The decisions were mine: narrowing to identification, dropping Brahmi and detection, keeping YOLO as the baseline, adding the 22k model, and widening the learning-rate search. Every photo and annotation is my own fieldwork.

[Only say the repo is public and Mr. Cochran is a collaborator once that's true.]"""

deck.save(str(OUT))
print("wrote", OUT, len(deck.slides), "slides")
