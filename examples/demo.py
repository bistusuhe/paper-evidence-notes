"""Materialize the illustrative ledger for the bundled fictional fragment."""
import json
import sys
from pathlib import Path

index_path, ledger_path = map(Path, sys.argv[1:])
source = json.loads(index_path.read_text(encoding="utf-8"))["sha256"]
notes = [
    {"id": "N1", "claim": "在 20 °C 的遮阴台架重复测量 12 次，绝对误差中位数为 2 g。",
     "evidence": [{"source": source, "block": "p1.b3",
                   "quote": "At 20 C, the median absolute error was 2 g on the shaded bench (12 repeat measurements)."}]},
    {"id": "N2", "claim": "室外漂移未评估。", "links": ["N1"],
     "evidence": [{"source": source, "block": "p1.b4", "quote": "Outdoor drift was not evaluated."}]}
]
ledger_path.write_text(json.dumps({"notes": notes}, ensure_ascii=False, indent=2), encoding="utf-8")

