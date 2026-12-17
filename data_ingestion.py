"""Day 1: inspect raw CSVs, profile fund master, and validate NAV coverage.

Usage: python data_ingestion.py --data-dir data/raw --expected-count 10
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd


def find_column(frame: pd.DataFrame, aliases: tuple[str, ...]) -> str | None:
    normalize = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
    lookup = {normalize(c): c for c in frame.columns}
    return next((lookup[normalize(s)] for s in aliases if normalize(s) in lookup), None)


def code_set(frame: pd.DataFrame, column: str) -> set[str]:
    # Preserve exact identifiers, but normalize common CSV integer-to-float artifacts.
    s = frame[column].astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
    return set(s[s.notna() & s.ne("") & s.ne("<NA>")].tolist())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--expected-count", type=int, default=10)
    args = parser.parse_args()
    files = sorted(args.data_dir.glob("*.csv"))
    if not files:
        print(f"No CSV datasets found in {args.data_dir.resolve()}; provide the 10 raw CSVs.")
        return 1
    print(f"Found {len(files)} CSV files; expected {args.expected_count}.")
    issues = []
    if len(files) != args.expected_count:
        issues.append(f"Expected {args.expected_count} CSV files, found {len(files)}")
    loaded: dict[str, pd.DataFrame] = {}
    report = ["# Day 1 data quality report", "", f"CSV files located: {len(files)} (expected {args.expected_count})", ""]
    for file in files:
        print(f"\n=== {file.name} ===")
        try:
            df = pd.read_csv(file, low_memory=False, dtype_backend="numpy_nullable")
        except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as exc:
            note = f"{file.name}: cannot parse CSV: {exc}"
            issues.append(note)
            print(note)
            continue
        loaded[file.stem.lower()] = df
        print("shape:", df.shape)
        print("dtypes:\n", df.dtypes.to_string())
        print("head:\n", df.head().to_string(index=False))
        blanks = df.isna().sum()
        duplicates = int(df.duplicated().sum())
        cols_dup = df.columns[df.columns.duplicated()].tolist()
        issues.extend([f"{file.name}: {int(n)} missing in {col}" for col, n in blanks.items() if n])
        if duplicates:
            issues.append(f"{file.name}: {duplicates} exactly duplicated rows")
        if cols_dup:
            issues.append(f"{file.name}: duplicate column names: {cols_dup}")
        report.append(f"- **{file.name}**: {df.shape[0]} rows, {df.shape[1]} columns; {duplicates} duplicated rows; {int(blanks.sum())} null cells")

    master = loaded.get("fund_master")
    nav = loaded.get("nav_history")
    if master is None or nav is None:
        issues.append("Expected fund_master.csv and nav_history.csv for code validation")
        report.append("\n## Fund master and NAV validation\nNot run: fund_master.csv or nav_history.csv missing.")
    else:
        report.append("\n## Fund master categories")
        for label, aliases in {
            "fund houses": ("fund_house", "amc", "fund_house_name", "asset_management_company"),
            "categories": ("category", "scheme_category", "fund_category"),
            "sub-categories": ("sub_category", "subcategory", "scheme_subcategory", "scheme_sub_category"),
            "risk grades": ("risk_grade", "risk_level", "risk", "riskometer"),
        }.items():
            col = find_column(master, aliases)
            if col is None:
                print(f"{label}: column not found (checked: {aliases})")
                report.append(f"- {label}: field not found")
            else:
                vals = sorted(master[col].dropna().astype(str).unique())
                print(f"{label} ({len(vals)}):", vals)
                report.append(f"- {label} ({len(vals)} unique): {', '.join(vals)}")
        master_col = find_column(master, ("amfi_code", "scheme_code", "amfi_scheme_code", "code"))
        nav_col = find_column(nav, ("amfi_code", "scheme_code", "amfi_scheme_code", "code"))
        if not master_col or not nav_col:
            issues.append("Code validation cannot run: no matching scheme code columns")
            report.append("\nCode validation: BLOCKED (missing scheme code columns)")
        else:
            source_codes, nav_codes = code_set(master, master_col), code_set(nav, nav_col)
            missing = sorted(source_codes - nav_codes)
            print(f"Master unique codes: {len(source_codes)}; NAV unique codes: {len(nav_codes)}")
            print(f"Master codes absent from NAV history: {len(missing)}", missing[:50])
            report.extend(["", "## AMFI scheme code coverage", f"- Master codes: {len(source_codes)}", f"- NAV history codes: {len(nav_codes)}", f"- Master codes absent from NAV: {len(missing)}", f"- Missing codes: {', '.join(missing) if missing else 'None'}"])
            if missing:
                issues.append(f"{len(missing)} fund_master codes absent from nav_history")
    report.extend(["", "## Observed anomalies", *(f"- {i}" for i in issues)] if issues else ["", "## Observed anomalies", "- None detected by these checks."])
    Path("reports").mkdir(exist_ok=True)
    Path("reports/day1_data_quality.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\nReport: reports/day1_data_quality.md")
    return 0 if not issues else 2


if __name__ == "__main__":
    raise SystemExit(main())
