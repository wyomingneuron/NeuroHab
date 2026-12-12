"""
Check that a custom event code was encoded, decoded and timed correctly in a NeuroHab log.

Usage:
    python verify_custom_event.py BNC_1.csv
    python verify_custom_event.py BNC_1.csv --code 18 --name TrialStart --test-n 10 --test-spacing-ms 500

Checks:
  1. Every row with pulseCount == code is labelled with the expected event name
     (a blank name means the ESP32 decoder step was skipped).
  2. No unnamed row has pulseCount code-1 or code+1 (a dropped or extra pulse; the logger
     leaves codes it does not know unnamed, so a miscounted 18 shows up as a blank 17 or 19).
  3. The running count column (default trialStartCount) increases by one per event.
  4. The first test_n events are test_spacing_ms apart (+/- tolerance) -- the startup
     verification schedule in NeuroHab-MEGA_custom_event_18.ino.
"""
import argparse
import sys

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--code", type=int, default=18)
    ap.add_argument("--name", default="TrialStart")
    ap.add_argument("--column", default="trialStartCount")
    ap.add_argument("--test-n", type=int, default=10)
    ap.add_argument("--test-spacing-ms", type=float, default=500)
    ap.add_argument("--tolerance-ms", type=float, default=50,
                    help="allowed timing error for the test schedule (default 50 ms: the 500 ms spacing "
                         "is after the ~33 ms code, and NH.run() adds loop time)")
    a = ap.parse_args()

    d = pd.read_csv(a.csv, index_col=False)
    ok = True

    by_code = d[d["pulseCount"] == a.code]
    by_name = d[d["event"] == a.name]
    print(f"{len(d)} rows; pulseCount {a.code}: {len(by_code)}; event '{a.name}': {len(by_name)}")

    wrong_name = by_code[by_code["event"].fillna("") != a.name]
    if len(wrong_name):
        ok = False
        print(f"FAIL: {len(wrong_name)} row(s) with pulseCount {a.code} not named '{a.name}' "
              f"(blank = ESP32 decoder not updated):")
        print(wrong_name[["millis", "event", "pulseCount"]].head().to_string())

    wrong_count = by_name[by_name["pulseCount"] != a.code]
    if len(wrong_count):
        ok = False
        print(f"FAIL: {len(wrong_count)} '{a.name}' row(s) with the wrong pulseCount:")
        print(wrong_count[["millis", "event", "pulseCount"]].head().to_string())

    if a.column in d.columns:
        c = by_name[a.column].to_numpy()
        if len(c) == 0:
            pass  # reported above
        elif not np.array_equal(c, np.arange(1, len(c) + 1)):
            ok = False
            print(f"FAIL: '{a.column}' does not count up 1, 2, 3 ... on '{a.name}' rows")
        else:
            print(f"OK: '{a.column}' counts 1..{len(c)}")
    else:
        ok = False
        print(f"FAIL: column '{a.column}' missing (CSV header / writeEntry not updated)")

    if a.test_n and len(by_name) >= a.test_n:
        t = by_name["millis"].to_numpy()[: a.test_n]
        gaps = t[1:] - t[:-1]
        expected = a.test_spacing_ms + a.code * 1.0 + 15  # spacing + pulse train (1 ms/pulse) + PSD
        bad = abs(gaps - expected) > a.tolerance_ms
        print(f"Test schedule gaps (ms): {', '.join(f'{g:.1f}' for g in gaps)} (expected ~{expected:.0f})")
        if bad.any():
            ok = False
            print("FAIL: test schedule spacing off")
        else:
            print("OK: test schedule timing")
    elif a.test_n:
        ok = False
        print(f"FAIL: fewer than {a.test_n} '{a.name}' events; test schedule incomplete")

    blank = d[d["event"].isna() | (d["event"].astype(str).str.strip() == "")]
    near = blank[blank["pulseCount"].isin([a.code - 1, a.code + 1])]
    if len(near):
        ok = False
        print(f"FAIL: {len(near)} unnamed row(s) with pulseCount {a.code - 1} or {a.code + 1} "
              f"(likely a dropped or extra pulse on a code-{a.code} event):")
        print(near[["millis", "event", "pulseCount"]].head().to_string())
    if len(blank):
        print(f"Note: {len(blank)} row(s) with no event name; pulseCounts: "
              f"{sorted(blank['pulseCount'].unique().tolist())}")

    print("PASS" if ok else "CHECK FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
