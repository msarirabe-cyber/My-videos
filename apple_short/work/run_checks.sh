#!/usr/bin/env bash
cd "$(dirname "$0")/.."
V=${VERSION:-noppl}; out=build/$V/check_report.jsonl; : > $out
for sh in A1 A2 A3 B1 B2 B3 C1 C2 D1 D2; do
  VERSION=$V /opt/bpyenv/bin/python work/checks.py $sh --step 2 2>&1 | grep '^REPORT' | cut -c8- >> $out
done
echo CHECKS_DONE
