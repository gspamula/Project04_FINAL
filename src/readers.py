"""The four readers compared in Project 04, and the data they all share.

Every reader is trained by the SAME loop (train_reader.py) on the SAME crops, so differences
come from the network and its pretraining, not from different training recipes.

  name            library       network        pretraining     parameters
  yolo26n_cls     Ultralytics   YOLO26n-cls    ImageNet-1k     ~2.8 M   (baseline)
  resnet50        torchvision   ResNet-50      ImageNet-1k     ~25.6 M
  convnext_t      timm          ConvNeXt-Tiny  ImageNet-1k     ~28 M
  convnext_t22k   timm          ConvNeXt-Tiny  ImageNet-22k    ~28 M    (one-change follow-up)
"""
import csv
from pathlib import Path

import torch
import torch.nn as nn
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CROPS = ROOT / "data/crops"
CLASSES = ["A", "VA", "RA", "HA", "KHA"]          # earth, water, fire, wind, space
IMAGENET_MEAN, IMAGENET_STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
READERS = ["yolo26n_cls", "resnet50", "convnext_t", "convnext_t22k"]


def load_rows(split, box_source="gt"):
    """Crop records for one split. Images are loaded once into memory (there are < 700)."""
    rows = [r for r in csv.DictReader(open(CROPS / "crops.csv"))
            if r["split"] == split and r["box_source"] == box_source]
    for r in rows:
        r["image"] = Image.open(CROPS / split / f"{r['crop_id']}.png").convert("RGB")
        r["label"] = CLASSES.index(r["family"]) if r["family"] in CLASSES else -1
    return rows


class YoloLogits(nn.Module):
    """Ultralytics' classifier returns (probabilities, logits) in eval mode; always return logits."""
    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x):
        out = self.net(x)
        return out[1] if isinstance(out, tuple) else out


def build(name, n_classes=len(CLASSES)):
    """Return (model, normalisation mean, normalisation std) with a fresh 5-class head."""
    if name == "yolo26n_cls":
        from ultralytics import YOLO
        from ultralytics.nn.tasks import ClassificationModel
        net = YOLO(str(ROOT / "data/weights/yolo26n-cls.pt")).model.float()
        ClassificationModel.reshape_outputs(net, n_classes)
        for p in net.parameters():
            p.requires_grad = True
        return YoloLogits(net), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)   # Ultralytics feeds 0-1 pixels, no ImageNet scaling
    if name == "resnet50":
        import torchvision.models as tvm
        net = tvm.resnet50(weights="IMAGENET1K_V2")
        net.fc = nn.Linear(net.fc.in_features, n_classes)
        return net, IMAGENET_MEAN, IMAGENET_STD
    if name in ("convnext_t", "convnext_t22k"):
        import timm
        tag = "convnext_tiny.fb_in1k" if name == "convnext_t" else "convnext_tiny.fb_in22k"
        net = timm.create_model(tag, pretrained=True, num_classes=n_classes)
        return net, IMAGENET_MEAN, IMAGENET_STD
    raise ValueError(name)


def n_params(model):
    return sum(p.numel() for p in model.parameters())
