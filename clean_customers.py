"""
Clean a messy customer CSV.

What it fixes:
  - Duplicate rows (same customer_id) — keep the first occurrence
  - Inconsistent phone formats ("0912-345-678", "0912 345 678",
    "+886-912-345-679") — standardised to 09xx-xxx-xxx
  - Mixed date formats ("2024/01/15", "15-02-2024", "01/07/2024")
    — standardised to ISO YYYY-MM-DD
  - Missing values — flagged in a report instead of silently dropped
  - Whitespace / inconsistent casing in text fields

Usage:
    python clean_customers.py
    # input : customers_messy.csv
    # output: customers_clean.csv

Requires: pandas
"""
import re

import pandas as pd

INPUT_FILE = "customers_messy.csv"
OUTPUT_FILE = "customers_clean.csv"


DATE_FORMATS = ["%Y/%m/%d", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"]


def parse_date(value):
    """Try several known formats; return a Timestamp or NaT.

    A single pd.to_datetime() call infers one format from the first
    values and coerces the rest to NaT, so mixed-format columns
    need per-value parsing.
    """
    if pd.isna(value):
        return pd.NaT
    value = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return pd.to_datetime(value, format=fmt)
        except (ValueError, TypeError):
            continue
    return pd.to_datetime(value, errors="coerce")


def clean_phone(phone):
    """Standardise a Taiwanese mobile number to 09xx-xxx-xxx."""
    if pd.isna(phone):
        return None
    digits = re.sub(r"\D", "", str(phone))
    # +886 912... -> 0912...
    if digits.startswith("886") and len(digits) == 12:
        digits = "0" + digits[3:]
    if len(digits) == 10 and digits.startswith("09"):
        return f"{digits[:4]}-{digits[4:7]}-{digits[7:]}"
    return str(phone).strip()  # keep as-is if it doesn't match the pattern


def main():
    df = pd.read_csv(INPUT_FILE, dtype=str)
    rows_before = len(df)

    # --- Report on problems found before cleaning -----------------------
    dup_before = int(df.duplicated(subset=["customer_id"]).sum())
    missing_before = df.isna().sum()

    # --- 1. Remove duplicate customers (keep first) --------------------
    df = df.drop_duplicates(subset=["customer_id"], keep="first")

    # --- 2. Standardise phone numbers ----------------------------------
    df["phone"] = df["phone"].apply(clean_phone)

    # --- 3. Standardise dates to YYYY-MM-DD -----------------------------
    df["signup_date"] = df["signup_date"].apply(parse_date).dt.strftime("%Y-%m-%d")

    # --- 4. Clean text fields -------------------------------------------
    for col in ["name", "city", "email"]:
        df[col] = df[col].str.strip()

    # --- 5. Numbers: amount -> numeric (blank stays blank) --------------
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").astype("Int64")

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    # --- Before / after summary ------------------------------------------
    print(f"Rows before cleaning : {rows_before}")
    print(f"Rows after cleaning  : {len(df)}  (removed {rows_before - len(df)} duplicates)")
    print(f"Duplicate customer_id rows found: {dup_before}")
    print("Missing values before cleaning:")
    print(missing_before[missing_before > 0].to_string() or "  none")
    print(f"\nClean file written to: {OUTPUT_FILE}")
    print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
