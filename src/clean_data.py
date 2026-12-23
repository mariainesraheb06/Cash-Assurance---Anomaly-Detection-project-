"""Clean the CASH accounting report into one policy table.

Input : the original printed accounting report (``BASE EASIC.xlsx``)
Output: one row per policy, with typed amounts/dates and two derived
        features (``duree_jours`` and ``avenant_ou_lie``).

Usage (from the project root):
    python src/clean_data.py
    python src/clean_data.py "data/BASE EASIC.xlsx" data/CASH_clean_dataset.xlsx
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

AMOUNT_COLUMNS = ["prime_nette", "cp", "prime_com", "tva", "dt", "timbre", "fga", "total"]
OUTPUT_COLUMNS = [
    "produit", "police", "contrat", "effet", "echeance", "duree_jours",
    "prime_nette", "cp", "prime_com", "tva", "dt", "timbre", "fga", "total",
    "avenant_ou_lie",
]


def _text(value) -> str:
    return "" if value is None else str(value).strip()


def _number(value):
    """Convert a report cell to float.

    Handles numbers already typed in Excel, and text such as '1 234,56', '1.234,56',
    '1,234.56', '12345.6' or '(500)' (a negative amount in brackets).
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return np.nan
    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)
    text = str(value).strip().replace(" ", "").replace("\u00a0", "")
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    if "," in text and "." in text:
        # the separator that comes last is the decimal one
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    else:
        text = text.replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return np.nan
    return -number if negative else number

def read_report(raw_path: str | Path) -> tuple[pd.DataFrame, list[str]]:
    """Read the 22 product sections and keep only real policy rows.

    The report alternates: a product header row, policy rows, then a
    subtotal block (``Total ...``, a numeric line, ``TOTAL PRODUIT ...``).
    Policy rows are the only rows whose first cell starts with ``D<digit>``.
    """
    wb = openpyxl.load_workbook(raw_path, read_only=True, data_only=True)
    rows = wb.active.iter_rows(values_only=True)

    records: list[dict] = []
    products: list[str] = []
    product: str | None = None

    for row in rows:
        first = _text(row[0]) if row else ""

        # --- product section header -------------------------------------
        if first.lower().startswith("produit"):
            if first.lower() == "produit":
                product = _text(row[1]) if len(row) > 1 else None
            else:
                # First block puts the product name in the same cell:
                # "Produit                    Automobile"
                product = re.sub(r"(?i)^produit\s+", "", first).strip()
            if product:
                products.append(product)
            continue

        # --- keep only policy rows --------------------------------------
        if not re.match(r"^D\d", first):
            continue  # blank row, header repeat, Total / TOTAL PRODUIT row, ...

        values = list(row) + [None] * max(0, 12 - len(row))
        records.append({
            "produit": product,
            "police": first,
            "contrat": _text(values[1]),
            "effet": values[2],
            "echeance": values[3],
            "prime_nette": _number(values[4]),
            "cp": _number(values[5]),
            "prime_com": _number(values[6]),
            "tva": _number(values[7]),
            "dt": _number(values[8]),
            "timbre": _number(values[9]),
            "fga": _number(values[10]),
            "total": _number(values[11]),
        })

    return pd.DataFrame(records), products


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Type the columns and add the two data-derived features."""
    df = df.copy()
    df["produit"] = df["produit"].str.strip()
    df["police"] = df["police"].str.strip()
    df["contrat"] = df["contrat"].str.strip()

    for col in ("effet", "echeance"):
        df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in AMOUNT_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Cover length in calendar days, both start and end day included.
    df["duree_jours"] = (
        df["echeance"].dt.normalize() - df["effet"].dt.normalize()
    ).dt.days + 1

    # A linked row (amendment / renewal / refund) carries a second policy
    # reference after " / " in the policy number.
    df["avenant_ou_lie"] = df["police"].str.contains("/", regex=False).astype(int)

    return df[OUTPUT_COLUMNS]


def quality_summary(df: pd.DataFrame) -> dict:
    """Quick checks printed after cleaning."""
    amounts = df[AMOUNT_COLUMNS]
    parts = df[["prime_com", "tva", "dt", "timbre", "fga"]].sum(axis=1)
    return {
        "policies": len(df),
        "products": df["produit"].nunique(),
        "linked_rows": int(df["avenant_ou_lie"].sum()),
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_policy_numbers": int(df["police"].duplicated().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "zero_net_premium": int((df["prime_nette"] == 0).sum()),
        "negative_net_premium": int((df["prime_nette"] < 0).sum()),
        "negative_total": int((df["total"] < 0).sum()),
        "non_positive_duration": int((df["duree_jours"] <= 0).sum()),
        "premium_without_vat": int(((df["tva"] == 0) & (df["prime_com"] != 0)).sum()),
        "total_mismatch_over_1": int(((parts - df["total"]).abs() > 1).sum()),
        "bad_amounts": int(amounts.isna().sum().sum()),
    }


def clean(raw_path: str | Path, out_path: str | Path) -> pd.DataFrame:
    """Run the full cleaning and save the cleaned table as Excel."""
    raw, products = read_report(raw_path)
    df = build_features(raw)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(out_path, index=False)

    print(f"Read report: {raw_path}")
    print(f"Product sections: {len(products)} (unique: {len(set(products))})")
    for key, value in quality_summary(df).items():
        print(f"  {key:28s}: {value}")
    print(f"Saved: {out_path}")
    return df


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    raw_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data" / "BASE EASIC.xlsx"
    out_arg = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "data" / "CASH_clean_dataset.xlsx"
    clean(raw_arg, out_arg)
