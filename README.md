# Vehicle Manager

A native Home Assistant custom integration for vehicle maintenance, fuel tracking and running costs.

## Current status

**Early development — v0.6.1**

The integration currently provides:
- Multiple vehicle entries linked to existing Home Assistant odometer sensors.
- A dedicated **Vehicle Manager** sidebar panel.
- Overview of odometer, full-to-full fuel economy, recorded fuel fills and maintenance records.
- Forms for recording fuel fills and completed maintenance.
- Editing of existing completed maintenance records and recurring schedules.
- Explicit links between completed maintenance records and recurring schedules, with automatic migration of existing name-matched records.
- Forms for configuring maintenance intervals by kilometres, days, or both.
- Tables showing fuel history, maintenance history and configured schedules.
- Persistent local storage for fuel fills, maintenance history and schedules.
- Home Assistant sensors for odometer, fuel economy, next maintenance item and distance to next service.

## Installation

1. Update the integration files in `custom_components/vehicle_manager` (or update through HACS if installed as a custom repository).
2. Restart Home Assistant.
3. Open **Vehicle Manager** from the Home Assistant sidebar.
4. Add a vehicle through **Settings → Devices & services → Add integration → Vehicle Manager** if one is not already configured.

The panel is registered when at least one Vehicle Manager vehicle is configured. A full Home Assistant restart is required after updating the integration files.

## Vehicle Manager panel

The panel has three sections:

- **Overview:** odometer, calculated fuel economy, total recorded fuel spend, recent fills and maintenance schedules.
- **Fuel:** manually record the date, odometer, litres, optional station and whether the tank was filled completely. Automatic refuelling detection using configured fuel-level and odometer sensors is planned. View the full fuel history.
- **Maintenance:** record completed work, date, odometer, cost and notes; configure recurring distance and/or time intervals; view service history.

The panel communicates with the integration through its Home Assistant WebSocket API. Data remains in Home Assistant's local storage.

## Fuel economy

Fuel economy is calculated from consecutive full-tank records. All litres recorded after the previous full fill and up to the next full fill are included. The calculation is:

`(litres added between full fills ÷ distance travelled) × 100`

Record every fill, and mark only genuinely full fills as full. The result remains unavailable until two full-tank records with increasing odometer readings exist.

## Maintenance schedules

Set an interval in kilometres, days, or both. Link each completed maintenance record to its recurring schedule using the schedule selector. The linked record's date and odometer establish the next due point. Existing records with matching item names are linked automatically during upgrade.

Examples:
- Engine oil and filter: 15,000 km and 365 days.
- Brake fluid: 730 days.
- Tyre rotation: 10,000 km.

The panel displays schedule intervals and the last linked completion. Records and schedules can be edited from the Maintenance section. Deleting records and reminder controls are still planned.

## Data entry actions

The integration retains Home Assistant actions for automations and scripts. Fuel entries require only the date, odometer and litres; fuel prices and fuel costs are not tracked:

- `vehicle_manager.add_fuel`
- `vehicle_manager.add_maintenance`
- `vehicle_manager.set_maintenance_schedule`
- `vehicle_manager.update_maintenance`
- `vehicle_manager.update_maintenance_schedule`

See the action descriptions in **Developer Tools → Actions** for fields and selectors.

## Data and architecture

- Existing Home Assistant entities are used as data sources.
- Calculated values are exposed as native Home Assistant sensors.
- Home Assistant Recorder retains sensor history.
- Structured fuel and maintenance records are stored locally using Home Assistant's `Store` helper.
- No external database or cloud service is required.

## Current limitations

- Automatic refuelling detection is not yet implemented; fuel fills can be entered manually.
- Maintenance due-state calculations and reminders are still being developed.
- Fuel economy uses full-to-full records; it does not estimate consumption from partial tank records alone.

- The configured odometer source must provide a reliable distance reading. Vehicle Manager does not query OBD hardware directly; it reads the selected Home Assistant sensor.

## Planned modules

1. More detailed maintenance due calculations and reminders.
2. Edit/delete controls for fuel records.
3. Service history and expense reporting.
4. Tyre management and rotations.
5. Registration, insurance and warranty reminders.
6. Optional OBD/diagnostic history.

## Development

See [Home Assistant's integration development documentation](https://developers.home-assistant.io/docs/creating_integration_manifest/).
