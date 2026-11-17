import sys
from pathlib import Path

answer = Path(sys.argv[1]) / "answer.txt"
if answer.exists() and answer.read_text().strip() == "42":
    sys.exit(0)
print("answer.txt missing or not 42")
sys.exit(1)
