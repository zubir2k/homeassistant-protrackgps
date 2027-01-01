![Protrack GPS](custom_components/protrack_gps/brand/logo.png)

[![GitHub Repo stars](https://raw.githubusercontent.com/zubir2k/homeassistant-protrackgps/badges/stars.svg)](https://github.com/zubir2k/homeassistant-protrackgps/stargazers)
[![hacs_badge](https://raw.githubusercontent.com/zubir2k/homeassistant-protrackgps/badges/hacs-integration.svg)](https://github.com/hacs/integration)
[![Download Count](https://raw.githubusercontent.com/zubir2k/homeassistant-protrackgps/badges/installs.svg)](https://analytics.home-assistant.io/)
[![Buy](https://raw.githubusercontent.com/zubir2k/homeassistant-protrackgps/badges/belanja-coffee.svg)](https://zubirco.de/buymecoffee)
[![GitHub Release](https://raw.githubusercontent.com/zubir2k/homeassistant-protrackgps/badges/release.svg)](https://github.com/zubir2k/homeassistant-protrackgps/releases/)

> [!Note]
> Requires Home Assistant 2024.11 or newer. On Home Assistant 2026.11+ it installs from **Settings > Marketplace**.

> [!Important]
> **Prerequisites:** This integration uses the official **Protrack Open API**. If you normally log in via the Protrack mobile app, you must first ask your GPS tracker supplier/distributor to enable **Open API** access on your account.

Track and control your vehicles and GPS devices from **Protrack 365** directly inside Home Assistant with real-time location, telemetry sensors, alarm events, and remote commands.

## Features

- **Device Tracker (`device_tracker`)**: Live GPS coordinates (`latitude`, `longitude`), `course`, `gps_fix_time`, and `gps_status` attributes with native Home Assistant Map & Person integration.
- **Telemetry Sensors (`sensor`)**:
  - Speed (`km/h`), Total Mileage (`km`), Daily Mileage (`km`), Temperature (`°C`), Fuel (`L`)
  - Diagnostics: GPS Status, GPS Battery (`%`), External Voltage (`V`), Ignition Duration (`s`), RFID Driver, Last Communication, Last GPS Fix
- **Binary Sensors (`binary_sensor`)**:
  - Ignition (`accstatus`), Door (`doorstatus`), Fuel Supply (`oilpowerstatus`), Defence / Armed (`defencestatus`)
  - Diagnostics: GPS Online (`online`), Charging (`chargestatus`)
- **Alarm Events (`event`)**: Native Home Assistant `EventEntity` triggers for 51 Protrack alarm types (SOS, vibration, speeding, geofence in/out, collision, jamming, engine on/off, door open/close, etc.).
- **Remote Control (`lock`, `button`, & `protrack_gps.send_command`)**:
  - Door lock (`LOCKDOOR` / `UNLOCKDOOR`) and tracker restart (`RESET`) entities
  - `protrack_gps.send_command` action for `RELAY,1` (stop engine), `RELAY,0` (restore engine), `SET_MILEAGE`, `LOCKDOOR`, `UNLOCKDOOR`, and `RESET` with command response polling
- **Integration Health & Options**: Automatic Repair warnings when a tracker subscription expires or is blocked, Reauth flow, PII/IMEI-redacted diagnostics, and configurable polling interval (`30s`–`3600s`, default `120s`).
- **Multilingual**: Full English (`en`) and Bahasa Melayu (`ms`) UI and entity translations.

## Installation

### HACS / Marketplace (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=zubir2k&repository=homeassistant-protrackgps&category=integration)

1. Click the badge above (or open **HACS** / **Settings > Marketplace** in Home Assistant).
2. Search for **Protrack GPS** and install it.
3. Restart Home Assistant.

### Manual Installation

1. Download the latest `protrack_gps.zip` from [Releases](https://github.com/zubir2k/homeassistant-protrackgps/releases).
2. Extract the contents of `protrack_gps.zip` into your Home Assistant `config/custom_components/protrack_gps/` directory.
3. Restart Home Assistant.

## Setup

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=protrack_gps)

1. Click the badge above or go to **Settings > Devices & services > Add integration**.
2. Search for **Protrack GPS**.
3. Enter your **Protrack Open API** username and password.
4. Select the GPS trackers you want to monitor and click **Submit**.

## Example Automations

```yaml
alias: Notify on Protrack SOS or Vibration Alarm
triggers:
  - trigger: state
    entity_id: event.my_car_alarm
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type in ['sos', 'vibration', 'collision'] }}"
actions:
  - action: notify.mobile_app_phone
    data:
      title: "Protrack Alert: {{ trigger.to_state.attributes.event_type }}"
      message: "Speed: {{ trigger.to_state.attributes.speed }} km/h"
```

```yaml
alias: Notify when vehicle ignition turns on
triggers:
  - trigger: state
    entity_id: binary_sensor.my_car_ignition
    to: "on"
actions:
  - action: notify.mobile_app_phone
    data:
      title: "Vehicle Started"
      message: "Your vehicle ignition was turned on."
```

## 🗑️ Removal

1. Go to **Settings > Devices & services**, select **Protrack GPS**, open the three-dot menu, and click **Delete**.
2. Uninstall **Protrack GPS** from **HACS** (or remove `custom_components/protrack_gps/` if installed manually).
3. Restart Home Assistant.

## 🎖️ Credits & Attribution

- Co-authored by Khairul Safwan ([@wnas86](https://github.com/wnas86)) and Zubir Jamal ([@zubir2k](https://github.com/zubir2k)).
- Powered by the [Protrack 365 Open API](https://www.protrack365.com/api.jsp).

## 📢 Join us

<a href="https://home-assistant.my/projects.html">
  <picture>
    <source media="(prefers-color-scheme: dark)"
      srcset="https://home-assistant.my/badge/ha-malaysia-dark.png">
    <source media="(prefers-color-scheme: light)"
      srcset="https://home-assistant.my/badge/ha-malaysia.png">
    <img alt="Home Assistant Malaysia"
      src="https://home-assistant.my/badge/ha-malaysia.png" width="220">
  </picture>
</a>

## 📄 License

This project is licensed under the [MIT License](LICENSE).
