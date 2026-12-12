# Complete example files (code 18 = "TrialStart")

Release **v0.9.9** (commit `96673b5`) copies of the four firmware files, with every code-18 change already made. Each change is marked with a `TUTORIAL:` comment, so you can find them with a search.

| File | Changes |
|---|---|
| `NeuroHab_Lib/NeuroHab_Control.h` | `const int TRIAL = 18;` |
| `NeuroHab_Lib/NeuroHab_Control.cpp` | `"TRIAL"` mapped to `TRIAL` in `log_event()` |
| `NeuroHab-ESP_Logging/NeuroHab-ESP_Logging.ino` | Counter, header column, `TRIAL` printed in all 3 row writers (`writeEntry()` and both `writeEntryBatch()`), decoder branch |
| `NeuroHab_ESP_Logging_FP3002-MODIFIED/NeuroHab_ESP_Logging_FP3002-MODIFIED.ino` | Same six changes |

Use these as a reference, or to try the example straight away. **Don't copy them over your own files if you have changed those files since v0.9.9**, because your changes would be lost. In that case, apply the patches instead. From the repository root:

```
git apply "Tutorials/Event Encoding/01_Arduino_NeuroHab_Control/code18_arduino.patch"
git apply "Tutorials/Event Encoding/02_ESP32_Logging/code18_esp32.patch"
```

Or make the edits by hand, following the step READMEs.
