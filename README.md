# Vehicle Manager

A native Home Assistant custom integration for vehicle maintenance, fuel tracking and running costs.

## Current status

**Early development — v0.2.0**

The integration currently provides:
- Multiple vehicle entries, each linked to an existing Home Assistant odometer sensor.
- Persistent local storage for fuel fills, maintenance history and maintenance schedules.
- Fuel logging with date, odometer, litres, cost, station and full-tank flag.
- Full-to-full average fuel economy calculation (L/100 km).
- Total recorded fuel spend.
- Maintenance schedule intervals by kilometres, days, or both.
- Maintenance history entries with date, odometer, cost and notes.
- Sensors for next maintenance item and distance to next kilometre-based service.

## Installation

1. Copy `custom_components/vehicle_manager` into your Home Assistant `custom_components` directory, or install through HACS if configured as a custom repository.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration**.
4. Search for **Vehicle Manager**.
5. Enter a vehicle name and select its existing odometer sensor. The source sensor should report kilometres, miles or metres with a matching unit.

## Entering data

After adding a vehicle, open **Developer Tools → Actions** and select one of the Vehicle Manager actions. The vehicle selector uses the config entry ID for the relevant vehicle.

### Record a fuel fill

Action: `vehicle_manager.add_fuel`

Required fields:
- `vehicle_id`: Vehicle Manager config entry ID
- `odometer`: odometer reading in kilometres
- `litres`: litres added
- `cost`: total amount paid

Optional fields: `date` (YYYY-MM-DD), `station`, and `full_tank` (defaults to true).

For reliable L/100 km results, record every fill and mark only genuinely full fills as full tank. The calculation uses the distance between consecutive full fills and includes all litres added between them. It will remain unavailable until there are at least two full-tank records with increasing odometer readings.

### Record completed maintenance

Action: `vehicle_manager.add_maintenance`

Required fields: `vehicle_id`, `item` and `odometer`.

Optional fields: `date` (YYYY-MM-DD), `cost` and `notes`.

Use a consistent item name (for example, `Engine oil and filter`) so that completed records match the corresponding schedule.

### Configure a maintenance schedule

Action: `vehicle_manager.set_maintenance_schedule`

Required fields: `vehicle_id` and `item`.

Set `interval_km`, `interval_days`, or both. For example, an oil service every 15,000 km or 365 days can use both fields. A completed maintenance record with the same item name establishes the last-service date and odometer used for due calculations.

## Current sensors

Each vehicle creates:
- Odometer
- Average fuel economy
- Total fuel cost
- Next maintenance
- Distance to next service

The Next maintenance sensor includes schedule details as attributes, including last completion, due odometer, remaining kilometres and due date where applicable.

## Data and architecture

- Existing Home Assistant entities are used as data sources.
- Calculated values are exposed as native Home Assistant sensors.
- Home Assistant Recorder retains sensor history.
- Structured fuel and maintenance records are stored locally using Home Assistant's `Store` helper.
- No external database or cloud service is required.

## Current limitations

- Data entry is currently through Home Assistant Actions; a dedicated management interface is planned.
- Maintenance schedules become due-calculable after the first completed record for that item is entered.
- Fuel economy uses full-to-full records; it does not estimate consumption from partial tank records alone.
- Currency is currently displayed as AUD.
- No automatic reminders or notifications are configured yet.

## Planned modules

1. Dedicated management interface for vehicles, fuel and maintenance.
2. Due reminders and notification controls.
3. Service history and expense reporting.
4. Tyre management and rotations.
5. Registration, insurance and warranty reminders.
6. Optional OBD/diagnostic history.

## Development

See [Home Assistant's integration development documentation](https://developers.home-assistant.io/docs/creating_integration_manifest/).
