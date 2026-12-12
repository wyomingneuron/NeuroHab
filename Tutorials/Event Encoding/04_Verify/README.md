# Step iv: verify encoding, decoding and timing

Run the example sketch (or your own test schedule), then check the session's `BNC_1.csv`:

```
python verify_custom_event.py /path/to/NH_<n>/BNC_1.csv
```

The defaults match the example: code 18, name `TrialStart`, column `trialStartCount`, and 10 test events 500 ms apart. For another code:

```
python verify_custom_event.py BNC_1.csv --code 19 --name MyEvent --column myEventCount --test-n 20 --test-spacing-ms 250
```

Requires Python 3 with pandas and numpy.

## What it checks

| Check | Pass means | Fail usually means |
|---|---|---|
| Every row with `pulseCount` 18 is named `TrialStart` | ESP32 decoder works | Decoder branch missing, or old firmware on the ESP32 |
| No unnamed rows with `pulseCount` 17 or 19 | No dropped or extra pulses | Wiring or grounding noise, or another device pulsing at the same time |
| `trialStartCount` counts 1, 2, 3, … | Counter and CSV column are correct | Counter not incremented, or a row writer missed |
| The first 10 events are about 533 ms apart (± 50 ms) | Encoding and timing are correct | Codes lost or merged |

The expected gap is the 500 ms spacing plus the 18 ms pulse train plus the 15 ms separation, so about 533 ms.

Example output for a correct log:

```
15 rows; pulseCount 18: 14; event 'TrialStart': 14
OK: 'trialStartCount' counts 1..14
Test schedule gaps (ms): 532.4, 532.8, 533.4, 532.6, 532.9, 532.5, 532.6, 532.9, 532.0 (expected ~533)
OK: test schedule timing
PASS
```
