"""Step 3: final runs. Uses ONLY the settings frozen in results/tuning/selected.json.

Each reader is retrained with 5 seeds on the training crops and then predicts validation and
TEST. This is the only script that ever predicts the test set. Finished runs are skipped.
"""
import json
import subprocess
import sys

from readers import READERS, ROOT

SEEDS = [10, 11, 12, 13, 14]     # new seeds, different from the tuning seeds


def main():
    sel = json.load(open(ROOT / "results/tuning/selected.json"))
    missing = [r for r in READERS if r not in sel]
    if missing:
        sys.exit(f"tuning not finished for: {missing}")
    for reader in READERS:
        s = sel[reader]
        for seed in SEEDS:
            name = f"{reader}_lr{s['lr']:g}_s{s['size']}_seed{seed}"
            if (ROOT / "results/final/runs" / name / "summary.json").exists():
                continue
            subprocess.run([sys.executable, str(ROOT / "src/train_reader.py"), "--reader", reader,
                            "--lr", str(s["lr"]), "--size", str(s["size"]), "--epochs", str(s["epochs"]),
                            "--seed", str(seed), "--eval", "val", "test", "--out", "results/final/runs"], check=True)


if __name__ == "__main__":
    main()
