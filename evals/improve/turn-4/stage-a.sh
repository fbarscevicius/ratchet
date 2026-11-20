#!/bin/bash
cd "$(dirname "$0")/../../.."
run() { local label=$1 arm=$2 case=$3 runs=$4 pd=$5
  python3 tools/runner.py --label "$label" --case "$case" --runs "$runs" --model haiku --effort medium --arm "$arm" --keep-all --max-total-usd 12 --prompt-wrapper-file evals/arms/verify.md --plugin-dir "$pd" > "evals/results/$label.log" 2>&1
  echo "exit $?" >> "evals/results/$label.log"; }
(run imp4-a-current-code-long-warehouse-a current code-long-warehouse 10 .; run imp4-a-current-code-long-warehouse-d current code-long-warehouse 10 .) &
(run imp4-a-candidate-code-long-warehouse-a candidate code-long-warehouse 10 evals/improve/turn-4/candidate; run imp4-a-candidate-code-long-warehouse-d candidate code-long-warehouse 10 evals/improve/turn-4/candidate) &
(run imp4-a-current-code-long-warehouse-b current code-long-warehouse 10 .) &
(run imp4-a-candidate-code-long-warehouse-b candidate code-long-warehouse 10 evals/improve/turn-4/candidate) &
(run imp4-a-current-code-long-warehouse-c current code-long-warehouse 10 .) &
(run imp4-a-candidate-code-long-warehouse-c candidate code-long-warehouse 10 evals/improve/turn-4/candidate) &
wait; touch evals/results/imp4-a.done
