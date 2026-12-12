# Buffer Management: trading BNC inputs for a larger event buffer

The ESP32 logger stores incoming events in RAM before writing them to the SD card. Two settings size that storage:

| Setting | v0.9.9 value | Line | Meaning |
|---|---|---|---|
| `numPins` | 4 | 91 | Number of logged channels: the box input plus 0–3 BNC inputs |
| `buffer_size` | 90 | 94 | Events each channel can hold before the buffer is written to the SD card |
| `a_b_switch_count_max` | 60 | 95 | How full a buffer gets before it is swapped out and written (about 2/3 of `buffer_size`) |

Every buffer is sized `[numPins][buffer_size]`, so **memory scales with `numPins × buffer_size`**. Turning off BNC inputs you don't use frees memory that can go to a bigger buffer on the channels you keep. This tutorial shows the change for the most common case: **box channel only, with a 3× larger buffer**.

Line numbers are for `NeuroHab-ESP_Logging.ino` in v0.9.9. In `NeuroHab_ESP_Logging_FP3002-MODIFIED.ino` the same lines are 3 lines further down from line 643 onward, and every edit below applies to it unchanged.

## 1. How the buffers work

```
ISR (handlePulse1–4)          writes each event into the ACTIVE buffer, one row per channel
                              buffer A or B: [numPins][buffer_size]
checkForPulses()              when a_b_switch_count_max events have arrived (or 60 ms of quiet):
                                swap A <-> B (critical section)
                                copy the full buffer to local arrays
                                write it to BNC_1.csv … BNC_4.csv  (slow: SD card)
                              meanwhile the ISR keeps filling the other buffer
```

- **Why the buffer size matters:** while one batch is being written to the SD card, new events go into the other buffer. That buffer has room for `buffer_size − a_b_switch_count_max` more events (30 by default) before it is full.
- **Benefit of a bigger buffer:** it gives more room for bursts while the SD card is busy, and each SD write handles more events. That is how a bigger buffer can raise the sustained event rate.

## 2. Which channels `numPins` turns on

| `numPins` | Box input (`BNC_1.csv`) | BNC IN, GPIO 27 (`BNC_2.csv`) | BNC IN, GPIO 26 (`BNC_3.csv`) | BNC IN, GPIO 25 (`BNC_4.csv`) |
|---|---|---|---|---|
| 4 (default) | ✓ | ✓ | ✓ | ✓ |
| 3 | ✓ | ✓ | ✓ | — |
| 2 | ✓ | ✓ | — | — |
| 1 | ✓ | — | — | — |

- **Box input:** this is GPIO 5 (FED3) and GPIO 4 (MEGA), which share one channel. It is always on.
- **Disabled inputs:** their interrupts are not attached (`setup()`, lines 1537–1557). Their CSV files are still created but contain only the header.

## 3. The memory budget

Memory used by the event buffers, per setting:

| Where | Size | v0.9.9 (4 × 90) |
|---|---|---|
| Global buffers A and B (`pulseCounts`, `first_pulse_times`, `recent_pulse_times`) | 40 × numPins × buffer_size bytes | 14,400 B |
| Copies on the **loop task stack** inside `checkForPulses()` (`local_pulseCounts`, `local_first_pulse_times_2D`, `events[]`) | (12 × numPins + 4) × buffer_size bytes | **4,680 B** |

**The stack copy is the limit, not total RAM.**
- The Arduino-ESP32 loop task has a fixed stack, 8 KB by default, and the SD library needs part of it during writes.
- The global buffers are small compared with the ESP32's RAM.
- The comment in the code that `buffer_size = 100` crashes the system (at `numPins = 4`) matches this: it would need 5,200 B of stack instead of the validated 4,680 B.

**Rule:** keep `(12 × numPins + 4) × buffer_size ≤ 4,680`, the footprint validated in v0.9.9.

| `numPins` | Largest `buffer_size` | Suggested `buffer_size` | Suggested `a_b_switch_count_max` (≈ 2/3) |
|---|---|---|---|
| 4 | 90 | **90** (default) | 60 |
| 3 | 117 | 115 | 76 |
| 2 | 167 | 165 | 110 |
| 1 | 292 | **270** (this example) | 180 |

## 4. The change, step by step

### Step 1: add the channel guards (required for `numPins` < 4)

In v0.9.9, `checkForPulses()` refers to channels 1, 2 and 3 directly in nine places. With `numPins = 4` that's fine. With fewer channels, those lines read **past the end of the buffers**: an AddressSanitizer test of the same code reports an out-of-bounds read. Add a `numPins >` check to each of the nine places:

**Six loops that find the most recent pulse** (lines 972, 979, 986 for buffer A and 1002, 1009, 1016 for buffer B). Change each `for` line, using `> 1`, `> 2` or `> 3` to match the channel index:

```cpp
// before
    for (int i = 0; i < buffer_size; i++) {
      if (recent_pulse_times_A[1][i] == 0) {
// after
    for (int i = 0; numPins > 1 && i < buffer_size; i++) {
      if (recent_pulse_times_A[1][i] == 0) {
```

| Line | Channel index | Condition |
|---|---|---|
| 972 / 1002 | `[1]` | `numPins > 1 &&` |
| 979 / 1009 | `[2]` | `numPins > 2 &&` |
| 986 / 1016 | `[3]` | `numPins > 3 &&` |

**Three BNC writes at the end of the logging section** (lines 1259, 1263, 1267):

```cpp
// before
    if (local_pulseCounts[1][0] != 0) {  // if nothing to write don't write
// after
    if (numPins > 1 && local_pulseCounts[1][0] != 0) {  // if nothing to write don't write
```

Do the same with `numPins > 2` for `[2]` and `numPins > 3` for `[3]`.

- **Safe at the default:** the guards do nothing when `numPins = 4`, so they can stay in the file permanently.
- **No speed cost:** `numPins` is a `const`, so the compiler removes the disabled branches entirely.
- **Patch:** these nine edits are `01_channel_guards.patch`.

### Step 2: set the number of channels (line 91)

```cpp
const int numPins = 1;   // was 4: box input only
```

### Step 3: enlarge the buffer (lines 94–95)

```cpp
const int buffer_size = 270;           // was 90.   (12 × 1 + 4) × 270 = 4,320 B ≤ 4,680 B
const int a_b_switch_count_max = 180;  // was 60.   about 2/3 of buffer_size
```

Keep `a_b_switch_count_max` below `buffer_size`. The gap between them is the room left for events that arrive while the SD card is being written (90 events here, against 30 by default).

Steps 1–3 together are `02_box_only_270_buffer.patch`. The finished file is in `Complete_Example_Files/`, with each change marked `BUFFER TUTORIAL`.

### Step 4: check the stack headroom

Before trusting a new setting, measure how much loop stack is left. Temporarily add this to `loop()`:

```cpp
  static unsigned long lastStackPrint = 0;
  if (millis() - lastStackPrint >= 10000) {
    lastStackPrint = millis();
    Serial.print("Loop stack never used (bytes): ");
    Serial.println(uxTaskGetStackHighWaterMark(NULL));   // FreeRTOS, built into the ESP32 core
  }
```

Then run a high-rate session long enough for many SD writes.
- The printed value is the smallest amount of stack that has **never** been used. It should stay well above zero, at least about 1 KB, at your highest event rate.
- If it gets close to zero, reduce `buffer_size`.
- **Remove the print afterwards.** It shares the USB serial port with the log-transfer commands.

**Advanced:** recent Arduino-ESP32 cores (2.0 and later) let you enlarge the loop stack with `SET_LOOP_TASK_STACK_SIZE(16 * 1024);` at the top of the sketch. That would allow larger buffers, but it has not been validated with NeuroHab. If you use it, repeat the step 4 check and the step 5 validation.

### Step 5: validate throughput

A bigger buffer is expected to raise the sustained event rate on the channels you keep, but **re-measure it on your own setup before relying on it**:
- Use the throughput test from the manuscript (Figure 2): pulse trains at fixed rates for 5 s, 60 s and 120 s.
- Compare the counts logged in `BNC_1.csv` against the counts sent.
- Report the settings you used (`numPins`, `buffer_size`, `a_b_switch_count_max`) with your data.

## 5. Quick reference

| Goal | `numPins` | `buffer_size` | `a_b_switch_count_max` | Guards needed |
|---|---|---|---|---|
| All inputs (default) | 4 | 90 | 60 | No |
| Box + 2 BNC inputs | 3 | 115 | 76 | Yes |
| Box + 1 BNC input | 2 | 165 | 110 | Yes |
| Box only, largest buffer | 1 | 270 | 180 | Yes |

## Files

| File | What |
|---|---|
| `01_channel_guards.patch` | Step 1 only: the nine guards. Safe with any `numPins`. |
| `02_box_only_270_buffer.patch` | Steps 1–3: guards, `numPins = 1`, `buffer_size = 270`, `a_b_switch_count_max = 180` |
| `Complete_Example_Files/NeuroHab-ESP_Logging/NeuroHab-ESP_Logging.ino` | v0.9.9 logger with steps 1–3 applied |

Apply **one** of the two patches, from the repository root (they overlap, so don't apply both):

```
git apply "Tutorials/Buffer Management/02_box_only_270_buffer.patch"
```
