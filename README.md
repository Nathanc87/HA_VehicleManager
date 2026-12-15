# Vehicle Manager

A native Home Assistant custom integration for vehicle maintenance, fuel tracking and running costs.

## Current status

**Early development — v0.1.0**

The initial scaffold provides:
- UI-based vehicle setup.
- Selection of an existing Home Assistant odometer sensor.
- A Vehicle Manager odometer sensor and device.
- Support for configuring multiple vehicles as separate config entries.

## Installation

1. Copy `custom_components/vehicle_manager` into your Home Assistant `custom_components` directory.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration**.
4. Search for **Vehicle Manager**.
5. Enter a vehicle name and select its existing odometer sensor.

## Design principles

- Use existing Home Assistant entities as data sources.
- Expose calculated values as native Home Assistant sensors.
- Use Home Assistant Recorder for sensor history and statistics.
- Use Home Assistant's `Store` helper for structured records such as fuel fills, service events and expenses.
- Integrate with Todo and Calendar where useful; do not duplicate their data unnecessarily.

## Planned modules

1. Vehicle and odometer configuration.
2. Maintenance schedules and due calculations.
3. Fuel logging and fuel economy.
4. Service history and expenses.
5. Tyre management.
6. Dashboard examples and notifications.
7. Optional OBD/diagnostic integrations.

## Development

See [Home Assistant's integration development documentation](https://developers.home-assistant.io/docs/creating_integration_manifest/).
