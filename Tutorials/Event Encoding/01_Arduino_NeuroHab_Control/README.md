# Step ii: Arduino side (`NeuroHab_Lib/NeuroHab_Control.h` and `.cpp`)

The MEGA library holds the encoding in two places:

1. **`NeuroHab_Control.h`**: one `const int` per event (the number of pulses).
2. **`NeuroHab_Control.cpp`**: `log_event()`, which turns an event name into a pulse count and sends the pulse train.

Both edits are one line each.

## 1. `NeuroHab_Control.h`: add the code

Find the encoding block (v0.9.9, around line 141; search for `const int SPEC = 20;`):

```cpp
		// Encoding, pulsed to the logger.
		const int RP = 1;								// Encoding for right poke (ESP logs pulseCount 1 as "Right").
		const int LP = 2;								// Encoding for left poke (ESP logs pulseCount 2 as "Left").
		const int RW = 5;
		const int LW = 6;
		const int LED = 7;
		const int TONE = 8;
		const int FW = 9;
		const int WD = 10;								// Encoding for water dispensed.
		const int SPEC = 20;							// Encoding for special event (ESP logs pulseCount 20 as "SpecialEvent").
```

Add the new code below `SPEC`:

```cpp
		const int TRIAL = 18;							// Encoding for trial start (ESP logs pulseCount 18 as "TrialStart").
```

## 2. `NeuroHab_Control.cpp`: map a name to the code in `log_event()`

`log_event()` (v0.9.9, line 304) is the only function that sends codes to the logger:

```cpp
void NH_Control::log_event(const char* event) {
    int pulseCount = -1;

    if (strcmp(event, "RW") == 0)       { pulseCount = RW; }
    else if (strcmp(event, "LW") == 0)  { pulseCount = LW; }
    else if (strcmp(event, "FW") == 0)  { pulseCount = FW; }
    else if (strcmp(event, "WD") == 0)  { pulseCount = WD; }
    else if (strcmp(event, "LED") == 0)  { pulseCount = LED; }
    else if (strcmp(event, "TONE") == 0)  { pulseCount = TONE; }
    else if (strcmp(event, "SPEC") == 0)  { pulseCount = SPEC; }
    else if (strcmp(event, "TRIAL") == 0) { pulseCount = TRIAL; }   // <-- add this line
    else if (strcmp(event, "RP") == 0)  { pulseCount = RP; }
    else if (strcmp(event, "LP") == 0)  { pulseCount = LP; }

    if (pulseCount == -1) { return; }          // unknown names are silently ignored

    dualPulsePin_LOW(PINOUT_1, PINOUT_2, pulseCount, pulse_delay_micros);
    delay(PULSE_SEPAR_DELAY_MS);
}
```

What happens when you call it:
- `dualPulsePin_LOW()` drives **`PINOUT_1`** (pin 26, to the ESP32 logger) and **`PINOUT_2`** (pin 25, the BNC output) low and high `pulseCount` times, 500 µs each way. So any external system on the BNC output sees the same code.
- `delay(PULSE_SEPAR_DELAY_MS)` (15 ms) keeps the next code from merging with this one.

## 3. Send the code from a sketch

```cpp
NH.log_event("TRIAL");   // 18 pulses -> logged as "TrialStart"
```

- **Name must match:** the string has to match the one in `log_event()` exactly. A typo sends nothing, with no error, because unknown names return early.
- **Re-upload after editing:** the MEGA compiles the library into each sketch. After changing the `.h` or `.cpp`, re-upload every sketch that should send the new code.
- **Arduino libraries folder:** if the library is installed in your Arduino `libraries` folder, edit that copy, or copy the edited files there.

## Optional: a named helper

To use the code like the built-in events, add a method:

```cpp
// NeuroHab_Control.h, public section next to the other declarations
void trial_start();

// NeuroHab_Control.cpp
void NH_Control::trial_start() {
    log_event("TRIAL");
}
```

The full edited files are in `../Complete_Example_Files/NeuroHab_Lib/`. The exact changes are in `code18_arduino.patch`, which applies from the repository root with `git apply`.
