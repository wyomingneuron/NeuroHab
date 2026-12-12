/*
  NeuroHab tutorial: sending a custom event code (18, "TrialStart") to the ESP32 logger.

  Based on NeuroHab-MEGA_basic_lick. Licks are logged exactly as in basic_lick. In addition,
  a trial starts every TRIAL_INTERVAL_MS, and each trial start is sent to the logger as an
  18-pulse train, which the ESP32 logs as "TrialStart".

  Before uploading:
    1. NeuroHab_Control.h   : add   const int TRIAL = 18;                      (01_Arduino_NeuroHab_Control)
    2. NeuroHab_Control.cpp : add   "TRIAL" -> TRIAL to log_event()            (01_Arduino_NeuroHab_Control)
    3. ESP32 logger         : add the 18 -> "TrialStart" decoder and CSV column (02_ESP32_Logging)
  Without step 3 the logger still writes the row (pulseCount 18) but leaves the event name blank.

  On startup the sketch also sends a short verification schedule (step iv of the manuscript workflow):
  TEST_TRIALS trial-start codes TEST_SPACING_MS apart. Check the session's BNC_1.csv with
  04_Verify/verify_custom_event.py.
*/

/* IMPORT STATEMENTS ************************************************************************************************************************/
#include <NeuroHab_Control.h>

// NH Class Initialization
NH_Control NH;

// Tutorial settings
const unsigned long TRIAL_INTERVAL_MS = 10000;  // A trial starts every 10 s.
const int TEST_TRIALS = 10;                     // Verification codes sent once at startup.
const unsigned long TEST_SPACING_MS = 500;      // Spacing of the verification codes.

unsigned long lastTrialStart = 0;
unsigned long trialCount = 0;

void basic_lick() {
  if (NH.RW_lick()) {
    // NH.RW_dispense();
  }
  if (NH.LW_lick()) {
    // NH.LW_dispense();
  }
  if (NH.FW_lick()) {
    // NH.FW_dispense();
  }
}

void start_trial() {
  // Sends 18 pulses (about 18 ms) on the logger line, then waits PULSE_SEPAR_DELAY_MS (15 ms).
  // Any trial cue (LED, tone, etc.) would go here, after the code is sent.
  NH.log_event("TRIAL");
  trialCount++;
  lastTrialStart = millis();
}

void send_test_schedule() {
  // Fixed, known schedule so encoding, decoding and timing can be checked in the log.
  for (int i = 0; i < TEST_TRIALS; i++) {
    NH.log_event("TRIAL");
    delay(TEST_SPACING_MS);
  }
}

void setup() {
  Serial.begin(9600);

  // Setup NH device.
  NH.begin();
  delay(100);

  send_test_schedule();

  Serial.println("Starting...");
  lastTrialStart = millis();
}

void loop() {
  NH.run();

  basic_lick();

  if (millis() - lastTrialStart >= TRIAL_INTERVAL_MS) {
    start_trial();
  }
}
