"""Flag unusual policies: business rules + Isolation Forest.

Usage (from the project root):
    python src/detection.py                      # data/CASH_clean_dataset.xlsx -> data/flagged_policies.xlsx
    python src/detection.py INPUT.xlsx [OUTPUT.xlsx]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "CASH_clean_dataset.xlsx"
DEFAULT_OUTPUT = ROOT / "data" / "flagged_policies.xlsx"

BIG_PRODUCTS = ["Automobile", "Flotte Automobile", "CATNAT"]

# Review budget for the model: inside each big product, the 3% of policies with the most
# unusual combination of values are flagged. This is a RANKING cut-off, not a statistical
# test: every big product always gets about 3% flagged, however regular its data is.

MODEL_TOP_SHARE = 0.03
def load(path):
    df = pd.read_excel(path, dtype={"contrat": str})
    days = df["duree_jours"].clip(lower=1)
    df["prime_par_jour"] = df["prime_nette"] / days
    return df

def apply_rules(df):
    """Return {rule name: (points, boolean mask)}."""
    linked = df["avenant_ou_lie"] == 1
    taxes = df[["prime_com", "tva", "dt", "timbre", "fga"]].sum(axis=1)

    # robust distance from the product's usual premium per day (log scale)
    pos = df["prime_par_jour"].where(df["prime_par_jour"] > 0)
    logp = np.log(pos)
    med = logp.groupby(df["produit"]).transform("median")
    mad = (logp - med).abs().groupby(df["produit"]).transform("median")
    size = logp.groupby(df["produit"]).transform("count")
    z = 0.6745 * (logp - med) / mad.replace(0, np.nan)

    rate = df["tva"] / df["prime_com"].replace(0, np.nan)
    key = ["produit", "effet", "echeance", "prime_nette"]

    return {
        "Total does not match its parts": (50, (taxes - df["total"]).abs() > 1),
        "Negative amount without a linked policy": (40, (df["total"] < 0) & ~linked),
        "Zero net premium without a linked policy": (30, (df["prime_nette"] == 0) & ~linked),
        "No VAT outside CATNAT": (30, (df["tva"] == 0) & (df["prime_com"] != 0) & (df["produit"] != "CATNAT")),
        "VAT rate is not 19%": (25, (df["tva"] != 0) & ((rate - 0.19).abs() > 0.005)),
        "Premium per day far from product norm": (30, (z.abs() > 3.5) & (size >= 20)),
        "Same product, dates and premium as another row": (15, df.duplicated(key, keep=False) & (df["prime_nette"] > 0)),
    }

def model_score(df):
    """Isolation Forest per big product.

    Returns the percentile (0-100, higher = more unusual, ranked inside the product)
    and the raw anomaly score of the forest.
    """
    percentile = pd.Series(np.nan, index=df.index)
    raw = pd.Series(np.nan, index=df.index)
    for product in BIG_PRODUCTS:
        normal = ~((df["avenant_ou_lie"] == 1) & (df["prime_nette"] <= 0))
        part = df[(df["produit"] == product) & normal]
        if part.empty:
            continue
        base = part["prime_com"].abs().replace(0, np.nan)
        X = pd.DataFrame({
            "premium": np.sign(part["prime_nette"]) * np.log1p(part["prime_nette"].abs()),
            "days": part["duree_jours"],
            "fee": part["cp"],
            "stamp": part["dt"],
            "timbre_ratio": (part["timbre"] / base).fillna(0),
            "fga_ratio": (part["fga"] / base).fillna(0),
            "linked": part["avenant_ou_lie"],
        })
        model = IsolationForest(n_estimators=300, random_state=42).fit(X)
        s = pd.Series(-model.score_samples(X), index=part.index)
        raw[part.index] = s
        percentile[part.index] = s.rank(pct=True) * 100
    return percentile, raw

def detect(df):
    rules = apply_rules(df)
    points = sum(p * m.astype(int) for p, m in rules.values())
    df["reasons"] = ["; ".join(n for n, (_, m) in rules.items() if m.iat[i]) for i in range(len(df))]
    percentile, raw = model_score(df)
    df["model_score"] = percentile.round(1)
    df["model_raw"] = raw.round(3)
    unusual = df["model_score"] >= 100 * (1 - MODEL_TOP_SHARE)
    df.loc[unusual, "reasons"] = (df.loc[unusual, "reasons"] + "; Unusual combination (model)").str.lstrip("; ")
    df["risk_score"] = (points + 30 * unusual).clip(upper=100)
    med = df[df["prime_nette"] > 0].groupby("produit")[["prime_nette", "duree_jours"]].median()
    df["compare"] = [
        f"premium {a:,.0f} (usual {b:,.0f}), {c} days (usual {d:,.0f})"
        for a, b, c, d in zip(df["prime_nette"], df["produit"].map(med["prime_nette"]),
                              df["duree_jours"], df["produit"].map(med["duree_jours"]))
    ]
    counts = {n: int(m.sum()) for n, (_, m) in rules.items()}
    counts["Unusual combination (model)"] = int(unusual.sum())
    return df, counts

if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUTPUT
    if not src.exists():
        sys.exit(f"Input file not found: {src}\nRun src/clean_data.py first.")
    data, counts = detect(load(src))
    flagged = data[data["risk_score"] > 0].sort_values(["risk_score", "model_score"], ascending=False)
    out.parent.mkdir(parents=True, exist_ok=True)
    flagged.to_excel(out, index=False)
    for name, n in counts.items():
        print(f"{n:5d}  {name}")
    print(len(flagged), "policies flagged out of", len(data))
    print(f"Saved: {out}")
    print(flagged.head(20)[["produit", "police", "prime_nette", "duree_jours", "risk_score", "reasons"]].to_string())