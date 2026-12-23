"""Review the top flagged policies by hand and record whether each one is worth checking.

Usage (from the project root):
    python src/review.py                      # reads data/flagged_policies.xlsx, writes data/review_top20.xlsx
    python src/review.py INPUT.xlsx [OUTPUT.xlsx]
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "flagged_policies.xlsx"
out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data" / "review_top20.xlsx"
if not src.exists():
    sys.exit(f"Flagged file not found: {src}\nRun src/detection.py first.")

d = pd.read_excel(src).head(20)
answers, reasons = [], []
for i, r in enumerate(d.itertuples(), 1):
    print(f"\n--- {i}/{len(d)}: {r.produit} ---")
    print(f"Net premium: {r.prime_nette:,.2f} | Days: {r.duree_jours} | Score: {r.risk_score}")
    print(f"Flagged because: {r.reasons}")
    answers.append(input("Worth checking? (yes/no): ").strip())
    reasons.append(input("Why: ").strip())
d["worth_checking"], d["why"] = answers, reasons
out.parent.mkdir(parents=True, exist_ok=True)
d.to_excel(out, index=False)
print(f"\nSaved to {out}")