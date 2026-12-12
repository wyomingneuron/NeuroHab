# NeuroHab Tutorials

Step-by-step guides for extending NeuroHab. All line numbers refer to release **v0.9.9** (commit `96673b5`).

| Tutorial | What it covers |
|---|---|
| [Event Encoding](Event%20Encoding/README.md) | How behavioral events are sent from the Arduino MEGA to the ESP32 logger as TTL pulse trains, and how to add your own event code. Uses code **18 ("TrialStart")** as a worked example. |
| [Buffer Management](Buffer%20Management/README.md) | How the ESP32 logger's event buffers use memory, and how to turn off unused BNC inputs to give the remaining channel a larger buffer. Worked example: **box input only, buffer 90 → 270**. |

## Event Encoding at a glance

```
Event Encoding/
├── README.md                       How encoding works, the code table, the 4-step workflow
├── 01_Arduino_NeuroHab_Control/    Step ii:  add the code to NeuroHab_Control.h / .cpp
├── 02_ESP32_Logging/               Step iii: decode it and log it in NeuroHab-ESP_Logging.ino
├── 03_Example_Sketch/              A basic_lick-style sketch that sends code 18
├── 04_Verify/                      Step iv:  check the resulting BNC_1.csv
└── Complete_Example_Files/         v0.9.9 files with all code-18 changes already made
```

## Buffer Management at a glance

```
Buffer Management/
├── README.md                       Memory budget, channel table, 5-step change, validation
├── 01_channel_guards.patch         Required guards for numPins < 4 (safe at any setting)
├── 02_box_only_270_buffer.patch    Guards + numPins = 1, buffer_size = 270, switch max = 180
└── Complete_Example_Files/         v0.9.9 logger with the box-only, 270-event setup
```
