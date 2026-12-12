# Step iii: ESP32 side (`NeuroHab-ESP_Logging.ino`)

The logger needs **six small edits**: five in the SD logging code and one in the decoder. The pulse-counting interrupts and the A/B buffering are **not** changed: they already count any number of pulses, so the logger only has to be told what count 18 means.

If you also use `NeuroHab_ESP_Logging_FP3002-MODIFIED.ino`, make the same six edits there. Its line numbers are 3 higher from line 643 onward (shown in brackets below).

| # | What | v0.9.9 line | Search for |
|---|---|---|---|
| 1 | Running counter | 68 | `int SPEC = 0;` |
| 2 | CSV header column, in `writeHeader()` | 643 (646) | `SpecialEventCount");` |
| 3 | Row values in `writeEntry()` | 715 (718) | 1st `file.print(SPEC);` |
| 4 | Row values in `writeEntryBatch()`, single event name | 794 (797) | 2nd `file.print(SPEC);` |
| 5 | Row values in `writeEntryBatch()`, array of event names | 879 (882) | 3rd `file.print(SPEC);` |
| 6 | Decoder: 18 to "TrialStart" | 1242 (1245) | `== 20)` |

> **Edits 3, 4 and 5 are easy to miss.** The three row-writing functions look almost the same, and all three need the **same** two lines. Search for `file.print(SPEC);`: there must be exactly three matches, and each one needs the edit.

## How the logger gets from pulses to a row (context, no changes)

```
handlePulse1()/handlePulse2()   lines 127–529   ISR: timestamp first pulse, count pulses into the
                                                 active buffer; an event closes after 8 ms of silence
checkForPulses()                lines 940–1103   critical section: swap buffers A/B, copy the full one
                                lines 1105–1270  decode each pulse count to a name, update counters,
                                                 writeEntryBatch() to BNC_1.csv
```

The events array is created with `const char* events[buffer_size] = { "" };` (line 1110). A count with no decoder branch is still written, with its `pulseCount`, but with a **blank event name**. A missing decoder therefore never loses data, but the event is unlabelled.

## 1. Counter (line 68)

```cpp
int SPEC = 0;  // Special Event at 20
int TRIAL = 0; // Trial start at 18        <-- add
```

## 2. CSV header (line 643, in `writeHeader()`)

`setup()` writes this header to all four log files (`BNC_1.csv` to `BNC_4.csv`). Add the column name to the **end** of the header string:

```cpp
file.println("date,time,millis,event,pulseCount, ... ,leftinTimeoutCount,SpecialEventCount,trialStartCount");
//                                                                                        ^^^^^^^^^^^^^^^^ add
```

## 3–5. Row values: all three row-writing functions

The header names the columns. The values in each row are written by **three separate functions**, and **each one must print the new counter in the same position**, right after `SPEC`:

| # | Function (v0.9.9 line) | Writes | Edit at |
|---|---|---|---|
| 3 | `void writeEntry(String file_name, uint64_t timestamp, const char* event, int pulseCount = 0)` (649) | One row. Not called in v0.9.9, but kept for custom logging. | line 715 (718) |
| 4 | `void writeEntryBatch(String file_name, uint64_t timestamps[buffer_size], const char* event, uint32_t pulseCounts[buffer_size])` (723) | A batch with **one** event name: the BNC input files `BNC_2.csv` to `BNC_4.csv` | line 794 (797) |
| 5 | `void writeEntryBatch(String file_name, uint64_t timestamps[buffer_size], const char* events[buffer_size], uint32_t pulseCounts[buffer_size])` (802) | A batch with **one name per event**: the box file `BNC_1.csv` | line 879 (882) |

The two `writeEntryBatch()` functions have the same name and differ only in `event` vs `events[]`. Update **both**: if you only change the one for `BNC_1.csv`, the BNC input files get a header with one column more than their rows.

**Edit 3: `writeEntry()`** (2-space indent):

```cpp
  file.print(LIT);
  file.print(",");
  file.print(SPEC);
  file.print(",");        // <-- add
  file.print(TRIAL);      // <-- add
  file.println(",");
```

**Edit 4: `writeEntryBatch(..., const char* event, ...)`** (4-space indent, inside the `for` loop):

```cpp
    file.print(LIT);
    file.print(",");
    file.print(SPEC);
    file.print(",");        // <-- add
    file.print(TRIAL);      // <-- add
    file.println(",");
```

**Edit 5: `writeEntryBatch(..., const char* events[buffer_size], ...)`** (4-space indent, inside the `for` loop), the same two lines again:

```cpp
    file.print(LIT);
    file.print(",");
    file.print(SPEC);
    file.print(",");        // <-- add
    file.print(TRIAL);      // <-- add
    file.println(",");
```

If you add more than one new event, keep the same order in the header and in all three functions.

## 6. Decoder (line 1242, in `checkForPulses()`)

The decoder is a chain of `else if` branches, one per pulse count. Add a branch for 18, for example after the `== 20` branch:

```cpp
        else if (local_pulseCounts[0][i] == 20) {
          printStr = "SPEC";
          printCounts = 20;
          SPEC += 1;
          events[i] = "SpecialEvent";
        }

        else if (local_pulseCounts[0][i] == 18) {   // <-- add this branch
          printStr = "TRL ";                        // LCD label, exactly 4 characters
          printCounts = 18;                         // number shown on the LCD
          TRIAL += 1;                               // running counter (edit 1)
          events[i] = "TrialStart";                 // name written to the event column
        }
```

- `events[i]` is the text that appears in the `event` column. Analysis scripts match on it, so keep it stable once you start collecting data.
- `printStr` must be 4 characters, because it overwrites the previous label on the LCD.

## Resulting CSV

```
date,time,millis,event,pulseCount,...,SpecialEventCount,trialStartCount
12/12/26,14:00:01,1000.00,TrialStart,18,...,0,1,
12/12/26,14:00:01,1533.02,TrialStart,18,...,0,2,
```

Re-flash the ESP32 after editing. Sessions recorded before the change keep the old header; new sessions get the extra column.

The full edited files are in `../Complete_Example_Files/`. The exact changes are in `code18_esp32.patch`, which covers both loggers and applies from the repository root with `git apply`.
