# Example sketch: `NeuroHab-MEGA_custom_event_18`

A copy of `NeuroHab-MEGA_basic_lick` that also sends code 18:

| When | What it sends | Logged as |
|---|---|---|
| Once at startup | 10 × code 18, 500 ms apart (the verification schedule, step iv) | `TrialStart` |
| Every 10 s | 1 × code 18 (a trial start) | `TrialStart` |
| On each lick | Unchanged from basic_lick (`RW_lick()`, `LW_lick()`, `FW_lick()`) | `RightWater` / `LeftWater` / `FrontWater` |

The key line is:

```cpp
NH.log_event("TRIAL");
```

## Use

1. Make the library changes in `01_Arduino_NeuroHab_Control` (or copy `../Complete_Example_Files/NeuroHab_Lib/` into your Arduino libraries folder).
2. Flash the ESP32 logger with the changes in `02_ESP32_Logging`.
3. Open `NeuroHab-MEGA_custom_event_18/NeuroHab-MEGA_custom_event_18.ino`, select **Arduino Mega 2560**, and upload.
4. Let it run for a minute, then check that session's `BNC_1.csv` with `../04_Verify/verify_custom_event.py`.

## Adapting it

- **Interval and test schedule:** change `TRIAL_INTERVAL_MS`, `TEST_TRIALS` and `TEST_SPACING_MS` at the top of the sketch.
- **Trial logic:** put cues, rewards or timeouts in `start_trial()` after `NH.log_event("TRIAL")`, so the logged time marks the start of the trial.
- **Blocking:** `log_event()` blocks for the pulse train plus the 15 ms separation (about 33 ms for code 18). Licks during that time are not read, so avoid sending codes at high rates while a mouse is licking.
