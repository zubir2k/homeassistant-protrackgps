![Protrack GPS](custom_components/protrack_gps/brand/logo@2x.png)

[![GitHub Repo stars](https://img.shields.io/github/stars/zubir2k/homeassistant-protrackgps?style=social)](https://github.com/zubir2k/homeassistant-protrackgps/stargazers)
[![hacs_badge](https://img.shields.io/badge/HACS-Integration-41BDF5.svg)](https://github.com/hacs/integration)
![GitHub all releases](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&label=Download%20Count&suffix=%20installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.protrack_gps.total)
[![Buy](https://img.shields.io/badge/Belanja-Coffee-yellow.svg)](https://zubirco.de/buymecoffee)
[![GitHub Release](https://img.shields.io/github/release/zubir2k/homeassistant-protrackgps.svg)](https://github.com/zubir2k/homeassistant-protrackgps/releases/)

> [!Note]
> Requires Home Assistant 2024.11 or newer. On Home Assistant 2026.11+ it installs from **Settings > Marketplace**.

> [!Important]
> **Prerequisites:** This integration uses the official **Protrack Open API**. If you normally log in via the Protrack mobile app, you must first ask your GPS tracker supplier/distributor to enable **Open API** access on your account.

Track your vehicles and GPS devices from **Protrack 365** directly inside Home Assistant with real-time location, telemetry sensors, and status binary sensors.

## Features

- **Device Tracker (`device_tracker`)**: Live GPS coordinates (`latitude`, `longitude`), `course`, `gps_fix_time`, and `gps_status` attributes with native Home Assistant Map & Person integration (polled every 2 minutes).
- **Telemetry Sensors (`sensor`)**:
  - Speed (`km/h`), Total Mileage (`km`), Daily Mileage (`km`), Temperature (`°C`), Fuel (`L`)
  - Diagnostics: GPS Status, GPS Battery (`%`), External Voltage (`V`), Last Communication, Last GPS Fix
- **Binary Sensors (`binary_sensor`)**:
  - Ignition (`accstatus`), Door (`doorstatus`), Fuel Supply (`oilpowerstatus`), Defence / Armed (`defencestatus`)
  - Diagnostics: GPS Online (`online`), Charging (`chargestatus`)
- **Tracker Management**: Add or remove tracked devices anytime from **Configure** without re-adding the integration (unchecked devices are cleaned up automatically).
- **Reauthentication, Repairs & Diagnostics**: Automatic reauth prompt on credential errors, Integration Health Repair alerts for expired/blocked trackers, plus PII/IMEI-redacted diagnostics export.
- **Multilingual**: Full English (`en`) and Bahasa Melayu (`ms`) UI and entity translations.

## Installation

### HACS / Marketplace (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=zubir2k&repository=homeassistant-protrackgps&category=integration)

1. Click the badge above (or open **HACS** / **Settings > Marketplace** in Home Assistant).
2. Search for **Protrack GPS** and install it.
3. Restart Home Assistant.

### Manual Installation

1. Download the latest `protrack_gps.zip` from [Releases](https://github.com/zubir2k/homeassistant-protrackgps/releases).
2. Extract `custom_components/protrack_gps` into your Home Assistant `config/custom_components/` directory.
3. Restart Home Assistant.

## Setup

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=protrack_gps)

1. Click the badge above or go to **Settings > Devices & services > Add integration**.
2. Search for **Protrack GPS**.
3. Enter your **Protrack Open API** username and password.
4. Select the GPS trackers you want to monitor and click **Submit**.

## Example Automation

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

Join the Malaysian smart home community at [Home Assistant Malaysia](https://www.facebook.com/groups/homeassistantmalaysia).

## 📄 License

This project is licensed under the [MIT License](LICENSE).
