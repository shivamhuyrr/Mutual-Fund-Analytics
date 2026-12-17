"""Fetch historical NAV from MFapi.in and save each scheme's raw observations.

Usage: python live_nav_fetch.py
"""
from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import requests

SCHEMES = {
    125497: "HDFC Top 100 Direct",
    119551: "SBI Bluechip (requested label; verify API metadata)",
    120503: "ICICI Bluechip (requested label; verify API metadata)",
    118632: "Nippon Large Cap (requested label; verify API metadata)",
    119092: "Axis Bluechip (requested label; verify API metadata)",
    120841: "Kotak Bluechip (requested label; verify API metadata)",
}


def fetch(session: requests.Session, code: int, output: Path) -> None:
    endpoint = f"https://api.mfapi.in/mf/{code}"
    response = session.get(endpoint, timeout=40)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or payload.get("status") != "SUCCESS":
        raise ValueError(f"Unexpected API status for {code}: {payload!r:.180}")
    meta, data = payload.get("meta"), payload.get("data")
    if not isinstance(meta, dict) or not isinstance(data, list) or not data:
        raise ValueError(f"Unexpected/missing metadata or NAV records for {code}")
    if str(meta.get("scheme_code")) != str(code):
        raise ValueError(f"API scheme code mismatch: requested {code}, got {meta.get('scheme_code')}")
    output.mkdir(parents=True, exist_ok=True)
    name = str(meta.get("scheme_name", ""))
    print(f"{code}: API scheme = {name!r} ({len(data)} records)")
    with (output / f"nav_{code}.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["scheme_code", "scheme_name", "fund_house", "scheme_category", "date", "nav"])
        writer.writeheader()
        for row in data:
            if not isinstance(row, dict) or "date" not in row or "nav" not in row:
                raise ValueError(f"Malformed NAV entry for {code}")
            writer.writerow({"scheme_code": code, "scheme_name": name, "fund_house": meta.get("fund_house"), "scheme_category": meta.get("scheme_category"), "date": row["date"], "nav": row["nav"]})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/api"))
    parser.add_argument("--code", type=int, action="append", help="Only fetch specified scheme code (repeatable)")
    args = parser.parse_args()
    targets = args.code if args.code else list(SCHEMES)
    errors = 0
    with requests.Session() as session:
        session.headers.update({"User-Agent": "MutualFundAnalytics-Day1/1.0"})
        for code in targets:
            try:
                fetch(session, code, args.output_dir)
            except (requests.RequestException, ValueError, OSError) as exc:
                errors += 1
                print(f"FAILED {code}: {exc}")
            time.sleep(0.5)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
