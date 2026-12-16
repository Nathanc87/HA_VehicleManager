# Vehicle Manager

<p align="center">
  <img src="icon.svg" alt="Vehicle Manager logo" width="180">
</p>

A native Home Assistant custom integration for vehicle fuel tracking, fuel economy and maintenance management.

## Current status — v0.7.0

- Multiple vehicles linked to existing Home Assistant odometer and fuel-level sensors.
- Dedicated **Vehicle Manager** sidebar panel.
- Automatic fuel-fill detection from sustained fuel-level increases.
- Manual fuel entries remain available; automatic and manual entries can both be edited and deleted.
- Fuel-fill records include date, odometer, estimated litres and (for detected fills) before/after fuel percentages.
- Full-to-full fuel economy calculation, including intervening partial fills.
- Maintenance schedules by distance, time, or both.
- Editable and deletable maintenance history and schedules.
- Local persistent storage; no cloud service or external database.

## Installation

1. Add this repository to HACS as a custom integration repository, or copy `custom_components/vehicle_manager` into your Home Assistant configuration.
2. Install/update the integration.
3. Restart Home Assistant.
4. Open **Vehicle Manager** from the sidebar.
5. Add a vehicle through **Settings → Devices & services → Add integration → Vehicle Manager**.

## Fuel tracking

Configure the vehicle's odometer sensor, fuel-level sensor (percentage) and tank capacity in **Settings → Devices & services → Vehicle Manager → Configure**.

Automatic fill detection uses two adjustable settings:

- **Fuel rise threshold:** default 5 percentage points.
- **Stabilisation period:** default 5 minutes.

A fuel-level rise must remain above the threshold for the entire stabilisation period before Vehicle Manager records a fill. The litres added are estimated from the percentage change and configured tank capacity. For an 83 L tank, a 5 percentage-point rise represents approximately 4.2 L.

Detected entries are marked **Automatic** and retain the before/after percentages. The odometer reading is captured when the fill is confirmed. The entry can be edited or deleted from the Fuel tab. Manual entry remains available for fills that occur while Home Assistant is offline, when the fuel sensor is unavailable, or when the estimate needs correction.

Detection is deliberately conservative to reduce false fills from gauge movement, vehicle angle and fuel-level noise. Tune the threshold and stabilisation period to suit the vehicle's sensor behaviour.

Fuel economy is calculated between consecutive full-tank records. All litres recorded after the previous full fill and up to the next full fill are included:

`(litres added between full fills ÷ distance travelled) × 100`

Mark only genuinely full fills as full. Partial fills are accumulated until the next full-tank record.

## Maintenance

Create recurring schedules by kilometres, days, or both. Link completed maintenance records to a schedule so the latest completion establishes the next due point. Completed records and schedules can be edited or deleted.

## Home Assistant data

- Vehicle Manager reads the configured Home Assistant sensors; it does not connect directly to OBD hardware.
- Odometer values are normalised to kilometres.
- Fuel entries, maintenance records and schedules are stored locally using Home Assistant's `Store` helper.
- The integration exposes native sensors for odometer, average fuel economy, next maintenance item and distance to next service.
- Fuel prices and total fuel spend are not tracked.

## Logo and branding

The repository and sidebar panel use the included Vehicle Manager logo. The integration ships its own `custom_components/vehicle_manager/brand/icon.png`, which Home Assistant 2026.3 and newer uses on the integration and device pages. The Marketplace can use the same image from a published integration release. Older Home Assistant versions may not display local custom-integration branding.

## Development

See [Home Assistant's integration development documentation](https://developers.home-assistant.io/docs/creating_integration_manifest/).
