#!/usr/bin/env python3
"""Ingest raw records into playable case scripts (pipeline stage 1–3,6).

    python scripts/ingest_records.py --in /secure/tcm_cases_20k --out cases/ --n 300 --strata balanced

Pass --in synthetic (or a missing/empty dir) to use the built-in contamination-free
synthetic generator.
"""
import argparse
import sys

from pipeline.ingest.pipeline import ingest_records


def main() -> int:
    ap = argparse.ArgumentParser(description="ingest TCM records → cases")
    ap.add_argument("--in", dest="in_dir", required=True, help="records dir or 'synthetic'")
    ap.add_argument("--out", dest="out_dir", required=True)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--strata", default="balanced")
    args = ap.parse_args()
    n = ingest_records(args.in_dir, args.out_dir, n=args.n, strata=args.strata)
    print(f"ingested {n} cases → {args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
