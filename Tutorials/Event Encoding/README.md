# Event Encoding: adding a custom event

NeuroHab sends every behavioral event to the ESP32 logger as a **train of pulses on one shared line**. The **number of pulses is the event code**. The logger counts the pulses, looks the count up in its decoder, and writes one row to `BNC_1.csv` with the event name, the pulse count, and running totals for every event type.

This tutorial adds a new event, **code 18 = "TrialStart"**, end to end. Use the same steps for any other code.

## How a code travels from the MEGA to the SD card

```
MEGA (NeuroHab_Control)                        ESP32 (NeuroHab-ESP_Logging)
─────────────────────────                      ───────────────────────────────────────────
NH.log_event("TRIAL")                          ISR handlePulse1/2 (GPIO 4 / GPIO 5)
  └─ looks up "TRIAL" -> 18                      └─ timestamps the 1st pulse, counts the rest,
  └─ dualPulsePin_LOW(..., 18, 500 µs)              closes the event after 8 ms with no pulse
       18 pulses, 1 ms apart (≈18 ms)               (BOX_BNC_TIMEOUT_MICROS = 8000)
  └─ delay(PULSE_SEPAR_DELAY_MS)  = 15 ms        checkForPulses()  (A/B double buffer)
                                                  └─ decoder: pulseCount 18 -> "TrialStart"
                                                  └─ TRIAL += 1
                                                  └─ writeEntryBatch() -> one CSV row
```

- **Pulses:** 500 µs low and 500 µs high, so **1 ms per pulse**.
- **Separation:** after each code the MEGA waits `PULSE_SEPAR_DELAY_MS` (15 ms). This keeps consecutive codes apart, because the logger closes an event after 8 ms of silence.
- **Shared line:** FED3 sends its codes on the same logger input (GPIO 5; the MEGA uses GPIO 4). Both feed the same counter, so a code number means the same event whichever device sent it.

## Code table (v0.9.9)

| Code | Logged as | Sent by | Code | Logged as | Sent by |
|---|---|---|---|---|---|
| 1 | Right | FED3 | 11 | RightWithPellet | FED3 |
| 2 | Left | FED3 | 12 | LeftWithPellet | FED3 |
| 3 | Dispensed | FED3 | 13 | RightDuringDispense | FED3 |
| 4 | Retrieved | FED3 | 14 | LeftDuringDispense | FED3 |
| 5 | RightWater | MEGA / FED3 | 15 | RightinTimeOut | FED3 |
| 6 | LeftWater | MEGA / FED3 | 16 | LeftinTimeOut | FED3 |
| 7 | LED | MEGA / FED3 | **17** | *free* | |
| 8 | TONE | MEGA / FED3 | **18** | *free (used in this tutorial)* | |
| 9 | FrontWater | MEGA | **19** | *free* | |
| 10 | WaterDispensed | MEGA / FED3 | 20 | SpecialEvent | MEGA / FED3 |

**Choosing a code**
- Use a code no other device sends: **17, 18, 19, or 21 and up**.
- Keep it small. Each pulse costs 1 ms, and the MEGA is blocked while it sends (code 18 takes about 18 ms plus the 15 ms separation, about 33 ms in all).
- Avoid neighbors of codes you rely on if a miscount would be ambiguous. A code that loses one pulse is logged as the code below it.

## The 4-step workflow

| Step | Where | What | Guide |
|---|---|---|---|
| i | — | Pick an unused pulse count (here **18**) | table above |
| ii | `NeuroHab_Lib/NeuroHab_Control.h` and `.cpp` | Add `TRIAL = 18` and map `"TRIAL"` to it in `log_event()` | [01_Arduino_NeuroHab_Control](01_Arduino_NeuroHab_Control/README.md) |
| iii | `NeuroHab-ESP_Logging.ino` (and the FP3002 variant if you use it) | Decode 18 as `"TrialStart"`, count it, add a CSV column | [02_ESP32_Logging](02_ESP32_Logging/README.md) |
| iv | Your sketch, then the SD card | Send a known test schedule and check the log | [03_Example_Sketch](03_Example_Sketch/README.md), [04_Verify](04_Verify/README.md) |

Nothing else in the logging pipeline changes: the ISRs, the double buffer and the SD write path are untouched.

## Checklist

- [ ] Code is unused by the MEGA, FED3 and any other device on the box line
- [ ] `NeuroHab_Control.h`: new `const int` with the code
- [ ] `NeuroHab_Control.cpp`: new `else if` in `log_event()`
- [ ] ESP32 logger: counter variable, header column, decoder branch, and the new counter printed in **all three** row writers: `writeEntry()`, `writeEntryBatch(..., event, ...)` and `writeEntryBatch(..., events[], ...)`
- [ ] Same ESP32 changes in `NeuroHab_ESP_Logging_FP3002-MODIFIED.ino`, if you use it
- [ ] Re-upload **both** the MEGA sketch (it compiles the library) and the ESP32 logger
- [ ] Test schedule logged and checked with `verify_custom_event.py`

## Common mistakes

| Symptom in `BNC_1.csv` | Cause |
|---|---|
| No row at all | The library doesn't know the name. `log_event()` silently ignores names it can't find, so check that the string in your sketch exactly matches the one in `log_event()` (`"TRIAL"`). Also check that the sketch was recompiled after editing the library. |
| Row with `pulseCount` 18 but a blank `event` | ESP32 decoder branch missing, or the old logger firmware is still flashed |
| Column count differs between header and rows (in `BNC_1.csv` or in `BNC_2.csv` to `BNC_4.csv`) | A row writer was missed. All **three** need the same edit: `writeEntry()` and both `writeEntryBatch()` overloads. Search for `file.print(SPEC);`: there should be three matches. |
| Unnamed rows with `pulseCount` 17 or 19 | A dropped or extra pulse. Check wiring and grounding, and that nothing else pulses the line at the same time |
| A code twice as long, e.g. 36, or 18 plus another code | Two events merged. Something sent a code less than 8 ms after the previous one ended; keep `log_event()` calls on the MEGA, which always waits the 15 ms separation |

## Downstream analysis

- **`NeuroHab-Analyzer.py`** reads event names and columns from the CSV, so `TrialStart` and `trialStartCount` appear automatically.
- **Custom scripts** that read columns by position need updating, because the new column is added at the end of each row.
- **FED3:** to send the code from FED3 as well, add a matching constant in `FED3_firm/FED3.h` and call `BNC(TTLus, <code>)`, the same way `specialEvent` is sent.
