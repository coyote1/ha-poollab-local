"""Constants for PoolLab 1.0 Local BLE integration."""

DOMAIN = "poollab_local"

# ─── BLE UUIDs (from official Water-i.d. PoolLab 1.0 BLE API) ───────────────
# Source: https://github.com/100prznt/PoolLabIo / poollab.org/static/api/BLE.pdf

POOLLAB_SERVICE_UUID   = "a7ee04a9-507b-4910-a528-b619d5501924"
CHAR_CMD_MOSI_UUID     = "91bfa536-3036-4901-8813-3635fced7b90"  # Write commands here
CHAR_CMD_MISO_UUID     = "2ff18b59-195d-4ee1-b78c-0cbde3eff9c2"  # Read responses from here
CHAR_MISO_SIG_UUID     = "c2296c06-c7e0-4657-b42e-c8330826454c"  # Subscribe notifications here

# ─── Protocol constants ───────────────────────────────────────────────────────
PREAMBLE = 0xAB           # First byte of every command
COMMAND_LENGTH = 20       # Commands are always zero-padded to 20 bytes

# ─── Command IDs ─────────────────────────────────────────────────────────────
CMD_GET_INFO         = 0x01   # Returns device info (fw version, result count, battery, time)
CMD_SET_TIME         = 0x02   # Set device RTC
CMD_RESET_DEVICE     = 0x03   # Immediately restart (BLE will disconnect)
CMD_SLEEP_DEVICE     = 0x04   # Put device into standby
CMD_GET_MEASURES     = 0x05   # Read measurement results from flash
CMD_RESET_MEASURES   = 0x06   # Delete all saved measurements
CMD_CONTRAST_PLUS    = 0x08   # Increase LCD contrast
CMD_CONTRAST_MINUS   = 0x09   # Decrease LCD contrast
CMD_GET_UNIT         = 0x0A   # Read unit config (0=ppm, 1=mg/L)
CMD_SET_UNIT         = 0x0B   # Set unit config

# ─── Measurement parameter type IDs ──────────────────────────────────────────
# Each 16-byte measurement result contains a 1-byte type ID
PARAM_TYPES = {
    1:   {"name": "total_chlorine",       "friendly": "Gesamtchlor",          "unit_with": "mg/L", "unit_without": "ppm"},
    2:   {"name": "ozone",                "friendly": "Ozon",                  "unit_with": "mg/L", "unit_without": "ppm"},
    3:   {"name": "chlorine_dioxide",     "friendly": "Chlordioxid",           "unit_with": "mg/L", "unit_without": "ppm"},
    5:   {"name": "active_oxygen",        "friendly": "Aktivsauerstoff (MPS)", "unit_with": "mg/L", "unit_without": "ppm"},
    6:   {"name": "bromine",              "friendly": "Brom",                  "unit_with": "mg/L", "unit_without": "ppm"},
    7:   {"name": "hydrogen_peroxide",    "friendly": "Wasserstoffperoxid",    "unit_with": "mg/L", "unit_without": "ppm"},
    8:   {"name": "free_chlorine",        "friendly": "Chlor (frei)",          "unit_with": "mg/L", "unit_without": "ppm"},
    9:   {"name": "ph",                   "friendly": "pH-Wert",               "unit_with": None,   "unit_without": None},
    10:  {"name": "total_alkalinity",     "friendly": "Alkalinität",           "unit_with": "mg/L", "unit_without": "ppm"},
    11:  {"name": "cyanuric_acid",        "friendly": "Cyanursäure",           "unit_with": "mg/L", "unit_without": "ppm"},
    13:  {"name": "total_hardness_hr",    "friendly": "Gesamthärte HR",        "unit_with": "mg/L", "unit_without": "ppm"},
    23:  {"name": "calcium_hardness",     "friendly": "Kalziumhärte",          "unit_with": "mg/L", "unit_without": "ppm"},
    35:  {"name": "total_hardness",       "friendly": "Gesamthärte",           "unit_with": "mg/L", "unit_without": "ppm"},
    38:  {"name": "urea",                 "friendly": "Harnstoff",             "unit_with": "mg/L", "unit_without": "ppm"},
    39:  {"name": "phmb",                 "friendly": "PHMB",                  "unit_with": "mg/L", "unit_without": "ppm"},
    41:  {"name": "total_chlorine_liq",   "friendly": "Gesamtchlor (flüssig)", "unit_with": "mg/L", "unit_without": "ppm"},
    47:  {"name": "free_chlorine_liq",    "friendly": "Chlor frei (flüssig)",  "unit_with": "mg/L", "unit_without": "ppm"},
    48:  {"name": "ph_liq",               "friendly": "pH-Wert (flüssig)",     "unit_with": None,   "unit_without": None},
    128: {"name": "bound_chlorine",       "friendly": "Gebundenes Chlor",      "unit_with": "mg/L", "unit_without": "ppm"},
}

# ─── Measurement status codes ─────────────────────────────────────────────────
STATUS_OK         = 0x00
STATUS_UNDERRANGE = 0x01
STATUS_OVERRANGE  = 0x02
STATUS_CALCULATED = 0xFF

# ─── Device unit codes ────────────────────────────────────────────────────────
UNIT_PPM = 0x00
UNIT_MGL = 0x01

# ─── Options ──────────────────────────────────────────────────────────────────
CONF_ENABLED_PARAMS = "enabled_params"
DEFAULT_PARAMS = ["ph", "free_chlorine", "total_alkalinity", "cyanuric_acid"]

AVAILABLE_PARAMS = {
    "ph":               "pH-Wert",
    "free_chlorine":    "Chlor (frei)",
    "total_chlorine":   "Gesamtchlor",
    "total_alkalinity": "Alkalinität",
    "cyanuric_acid":    "Cyanursäure",
    "calcium_hardness": "Kalziumhärte",
    "total_hardness":   "Gesamthärte",
    "bromine":          "Brom",
    "active_oxygen":    "Aktivsauerstoff (MPS)",
    "hydrogen_peroxide":"Wasserstoffperoxid",
    "urea":             "Harnstoff",
    "phmb":             "PHMB",
}

# ─── Config entry keys ──────────────────────────────────────────────────────
CONF_ADDRESS = "address"
CONF_NAME    = "name"
