#!/bin/bash
# Waits for tuning to finish, then runs the frozen final runs and the one test evaluation.
cd "$(dirname "$0")"
while pgrep -f "src/tune.py" >/dev/null; do sleep 60; done
caffeinate -i .venv/bin/python src/final_runs.py > results/final_runs.log 2>&1 && \
.venv/bin/python src/evaluate.py > results/evaluate.log 2>&1
echo "done $(date)" >> results/final_runs.log
