"""Flag unusual policies: business rules + Isolation Forest.
Usage: python detection.py CASH_clean_dataset.xlsx
"""
import sys
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

BIG_PRODUCTS = ["Automobile", "Flotte Automobile", "CATNAT"]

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
    """Isolation Forest per big product; 0-100 percentile (higher = more unusual)."""
    score = pd.Series(np.nan, index=df.index)
    for product in BIG_PRODUCTS:
        normal = ~((df["avenant_ou_lie"] == 1) & (df["prime_nette"] <= 0))
        part = df[(df["produit"] == product) & normal]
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
        score[part.index] = pd.Series(-model.score_samples(X), index=part.index).rank(pct=True) * 100
    return score

def detect(df):
    rules = apply_rules(df)
    points = sum(p * m.astype(int) for p, m in rules.values())
    df["reasons"] = ["; ".join(n for n, (_, m) in rules.items() if m.iat[i]) for i in range(len(df))]
    df["model_score"] = model_score(df).round(1)
    unusual = df["model_score"] >= 97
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
    data, counts = detect(load(sys.argv[1]))
    flagged = data[data["risk_score"] > 0].sort_values(["risk_score", "model_score"], ascending=False)
    flagged.to_excel("flagged_policies.xlsx", index=False)
    for name, n in counts.items():
        print(f"{n:5d}  {name}")
    print(len(flagged), "policies flagged out of", len(data))
    print(flagged.head(20)[["produit", "police", "prime_nette", "duree_jours", "risk_score", "reasons"]].to_string())
