#!/bin/bash
cd "$(dirname "$0")/../../.."
run() { local label=$1 arm=$2 case=$3 runs=$4 pd=$5
  python3 tools/runner.py --label "$label" --case "$case" --runs "$runs" --model haiku --effort medium --arm "$arm" --keep-all --max-total-usd 12 --prompt-wrapper-file evals/arms/verify.md --plugin-dir "$pd" > "evals/results/$label.log" 2>&1
  echo "exit $?" >> "evals/results/$label.log"; }
(run imp3-a-current-code-wide-raceday-a current code-wide-raceday 10 .; run imp3-a-candidate-code-wide-raceday-a candidate code-wide-raceday 10 evals/improve/turn-3/candidate) &
(run imp3-a-current-code-wide-raceday-b current code-wide-raceday 10 .; run imp3-a-candidate-code-wide-raceday-b candidate code-wide-raceday 10 evals/improve/turn-3/candidate) &
(run imp3-a-current-code-wide-raceday-c current code-wide-raceday 10 .; run imp3-a-candidate-code-wide-raceday-c candidate code-wide-raceday 10 evals/improve/turn-3/candidate) &
(run imp3-a-current-code-wide-raceday-d current code-wide-raceday 10 .; run imp3-a-candidate-code-wide-raceday-d candidate code-wide-raceday 10 evals/improve/turn-3/candidate) &
(run imp3-a-current-code-wide-raceday-e current code-wide-raceday 10 .; run imp3-a-candidate-code-wide-raceday-e candidate code-wide-raceday 10 evals/improve/turn-3/candidate) &
(run imp3-a-current-code-wide-raceday-f current code-wide-raceday 10 .; run imp3-a-candidate-code-wide-raceday-f candidate code-wide-raceday 10 evals/improve/turn-3/candidate) &
wait; touch evals/results/imp3-a.done
