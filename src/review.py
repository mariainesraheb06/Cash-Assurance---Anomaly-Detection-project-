import pandas as pd

d = pd.read_excel("data/flagged_policies.xlsx").head(20)
answers, reasons = [], []
for i, r in enumerate(d.itertuples(), 1):
    print(f"\n--- {i}/20: {r.produit} ---")
    print(f"Net premium: {r.prime_nette:,.2f} | Days: {r.duree_jours} | Score: {r.risk_score}")
    print(f"Flagged because: {r.reasons}")
    answers.append(input("Worth checking? (yes/no): ").strip())
    reasons.append(input("Why: ").strip())
d["worth_checking"], d["why"] = answers, reasons
d.to_excel("data/review_top20.xlsx", index=False)
print("\nSaved to data/review_top20.xlsx")
