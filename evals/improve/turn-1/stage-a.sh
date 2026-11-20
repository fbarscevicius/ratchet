#!/bin/bash
cd "$(dirname "$0")/../../.."
run() { local label=$1 arm=$2 case=$3 pd=$4
  python3 tools/runner.py --label "$label" --case "$case" --runs 10 --model haiku --effort medium --arm "$arm" --keep-all --max-total-usd 12 --prompt-wrapper-file evals/arms/verify.md --plugin-dir "$pd" > "evals/results/$label.log" 2>&1
  echo "exit $?" >> "evals/results/$label.log"; }
(run imp1-a-current-code-long-warehouse-a current code-long-warehouse .) &
(run imp1-a-current-code-long-warehouse-b current code-long-warehouse .) &
(run imp1-a-current-code-long-warehouse-c current code-long-warehouse .) &
(run imp1-a-candidate-code-long-warehouse-a candidate code-long-warehouse evals/improve/turn-1/candidate) &
(run imp1-a-candidate-code-long-warehouse-b candidate code-long-warehouse evals/improve/turn-1/candidate) &
(run imp1-a-candidate-code-long-warehouse-c candidate code-long-warehouse evals/improve/turn-1/candidate) &
wait; touch evals/results/imp1-a.done
