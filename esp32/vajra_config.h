#pragma once

// Vajra hardware/configuration. Values marked TBD are disabled.

static const char LOWER_BOARD_ID[] = "VAJRA_LOWER";
static const char UPPER_BOARD_ID[] = "VAJRA_UPPER";

// 9048 CPR turntable information is not assumed here: telemetry is raw counts.
// IG32 CPR and all gear ratios are TBD: angle conversion is disabled.
static const bool INVERT_LOWER_M1 = false;
static const bool INVERT_LOWER_M2 = false;
static const bool INVERT_LOWER_M3 = false;

static const bool INVERT_UPPER_M4 = false;
static const bool INVERT_UPPER_M5 = false;
static const bool INVERT_UPPER_M6 = false;
static const bool INVERT_UPPER_M7 = false;

// 0 disables the firmware watchdog until a timeout is supplied and reviewed.
static const unsigned long COMMUNICATION_TIMEOUT_MS = 0;
