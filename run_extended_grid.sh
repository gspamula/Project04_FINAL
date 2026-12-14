#!/bin/bash
# Adds lr 0.003 to tuning (validation only), then re-runs final runs (skips finished ones) and the evaluation.
cd "$(dirname "$0")"
caffeinate -i .venv/bin/python src/tune.py > results/tuning_extended.log 2>&1 && \
caffeinate -i .venv/bin/python src/final_runs.py > results/final_runs.log 2>&1 && \
.venv/bin/python src/evaluate.py > results/evaluate.log 2>&1
echo "done $(date)" >> results/final_runs.log
