# Changelog

All notable changes to **Protrack GPS** (`homeassistant-protrackgps`) are documented in this file.

## [0.3.0] - 2026-12-12

### Added
- **Alarm Events (`event` platform)**: Polls `/api/alarm/list2` and fires Home Assistant `EventEntity` triggers for all 51 Protrack alarm types (SOS, vibration, speeding, geofence in/out, collision, jamming, engine on/off, door open/close, etc.).
- **Door Lock Control (`lock` platform)**: Lock and unlock vehicle doors (`LOCKDOOR` / `UNLOCKDOOR`) on supported trackers.
- **Tracker Reset (`button` platform)**: Diagnostic restart button (`RESET`) to reboot compatible trackers.
- **Remote Command Service (`protrack_gps.send_command`)**: Send `LOCKDOOR`, `UNLOCKDOOR`, `RELAY,1` (stop engine), `RELAY,0` (restore engine), `RESET`, or `SET_MILEAGE` with optional response polling via `/api/command/query`.
- **Additional Telemetry Sensors**: Added `Ignition duration` (`acctime`) and `RFID driver` (`driver`) diagnostic sensors.
- **Integration Health Repairs**: Automatically raises and clears Home Assistant Repair issues when a tracker reports `Expired` (`datastatus == 3`) or `Blocked` (`datastatus == 5`).

## [0.2.0] - 2026-12-11

### Added
- Initial co-authored release (`@wnas86` & `@zubir2k`) with full HACS & Hassfest compliance.
- Config flow, Options flow (configurable polling interval `30s–3600s` & device selection), and Reauth flow.
- `device_tracker`, `sensor`, and `binary_sensor` platforms (`oilpowerstatus`, `defencestatus`, `course`, `StateClass`, `EntityCategory`).
- PII/IMEI-redacted `diagnostics.py`, English (`en`) and Bahasa Melayu (`ms`) translations, and optimized light/dark brand assets.
