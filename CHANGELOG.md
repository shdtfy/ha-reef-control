# Changelog

## 0.18.0 – Interactive measurement and dosing charts

- Compare measurements and linked doses on one timeline with separate scales. Tap a point or bar for details. Nearby doses share a bar when space is limited.
- Toggle dosing bars or open the chart in full screen.
- Expand Auswertung for the change between readings, target status, totals and average recorded volume per day. The average includes days without entries.
- Expand Dosierungen for the selected period or Alle Messungen for the full measurement history.

Existing data is preserved. Restart Home Assistant after updating and reload the dashboard.

## 0.17.0 – Measurement and Dosing History

- Open **Verlauf** on each product to see its own entries, total volume, daily average and entry count. Each product remembers its selected period while the card stays open. The average includes days without entries.
- Review measurements and doses in compact tables. Use the three-dot menu to edit or delete a record.
- Match linked products to measurements by color. Nearby dose markers stack above the chart. The summary shows the linked volume for the selected period.
- Keep the chart scale at or above zero for nonnegative readings.

Existing journal data is preserved. No migration is required.

## 0.16.0 – Dosing Journal

Open **Dosierungen** on the existing measurement journal card to see what you recorded today for each aquarium. Each product shows the total volume and individual times.

- Save a usual amount in mL and log it with one tap. You can also backdate, edit or delete entries.
- Review previous entries before confirming a second dose of the same product on the same day.
- Browse 7, 30, 90 or 365 days of history. Link a product to a water parameter to see dose markers on its chart.
- Get an optional daily phone reminder when a product marked **Täglich** has no entry.

A missing entry does not prove that a dose was missed. Check what you actually added before dosing again. The journal only records doses and never operates pumps.

### Upgrade

Back up Home Assistant, update Reef Control in HACS, restart Home Assistant and reload the dashboard. Your existing measurement card and readings stay in place.

For reminders, import the [dosing reminder blueprint](https://github.com/shdtfy/ha-reef-control/blob/v0.16.0/blueprints/automation/reef_control/dosing_reminder.yaml) separately and create an automation. Select a manual Reef Control measurement from the aquarium, your reminder time and your phone.

## 0.15.0 – Custom Reef Icons

Give your aquarium overview, ICP reports and manual measurements distinct icons so you can tell them apart in the navigation bar.

| Dashboard or view | Icon | Design |
| --- | --- | --- |
| Reef Control | `reef:control` | Monitor with a fish |
| Reef ICP | `reef:icp` | Laboratory flask |
| Manual measurements | `reef:measurements` | Clipboard with a trend line |

Reef Control registers all three icons automatically. You choose where to use them. Existing dashboards, cards and measurement history stay unchanged.

### Upgrade

1. Update Reef Control to **v0.15.0** in HACS and restart Home Assistant.
2. Reload the browser or fully close and reopen the Companion App.
3. Edit the dashboard or view, search for `reef:` in the icon picker, select an icon and save.

## 0.14.0 – Manual Measurement Journal

Track KH, calcium, magnesium, nitrate and phosphate in a separate dashboard card. The journal uses your existing Reef Control manual entities and keeps Reef ICP results separate.

- Save repeated values as separate tests, including their date, time, method and notes.
- Add past measurements without replacing a newer reading. Edit or delete individual records.
- Explore 7, 30, 90 or 365 days of data with trends, configurable target ranges and summary statistics.
- Export all readings for a parameter as CSV. New journal entries are stored locally per aquarium, independently of Recorder retention.

### Upgrade

Back up Home Assistant, update Reef Control and restart Home Assistant. Your existing overview card stays in place. Add a new manual dashboard card with this configuration.

```yaml
type: custom:reef-measurements-card
```

The last restored manual reading is used when available. For older readings, open each parameter and select **Frühere HA-Messungen übernehmen**. Only records still available in Home Assistant Recorder can be imported.

## 0.13.2 – ATO Improvements & Dashboard Fixes

### New Features
- Added estimated ATO reservoir runtime after the first complete consumption day.
- Added a rolling average based on up to seven days of water consumption.
- Added average daily water consumption in liters per day.
- Added remaining runtime in hours when less than 24 hours remain.
- Added a provisional indicator while fewer than seven days of consumption data are available.

### Improvements
- Improved ATO reservoir information and readability.
- Limited remaining reservoir volume to two decimal places.
- Improved handling of missing consumption history.
- Preserved existing reservoir levels and consumption history.
- Updated Reef Control Card to version 0.1.16.

### Bug Fixes
- Fixed incorrect selection of ICP salinity values instead of the configured Reef Control salinity sensor.
- Fixed `[object Object]` being displayed in the salinity status.
- Fixed duplicate "OK" messages in the water level display.
- Fixed estimated reservoir runtime remaining unknown during the initial seven-day learning period.

### Compatibility
- Existing configurations remain compatible.
- No changes to ATO pump control or safety mechanisms.
- No additional hardware required.
## 0.13.0 – ATO Reservoir Management

### New Features
- Added automatic estimation of the remaining ATO reservoir volume.
- Added configurable reservoir capacity (default 30 L).
- Added configurable low water warning threshold (default 5 L).
- Added support for existing daily water consumption sensors in liters and milliliters.
- Added estimated remaining runtime based on seven complete days of water consumption.
- Added manual reservoir volume correction.
- Added a button to confirm a completely refilled reservoir.

### New Home Assistant Entities
- Estimated ATO volume remaining (L)
- Estimated ATO reservoir level (%)
- Estimated ATO days remaining
- ATO reservoir low binary sensor
- Manual remaining volume adjustment
- ATO tank full button

### Dashboard Card v0.1.14
- Added a dedicated ATO reservoir section.
- Added a graphical reservoir level indicator.
- Added remaining volume, percentage and estimated days remaining.
- Added visual low water warnings.
- Added refill confirmation and manual correction controls.
- Added warnings for unavailable consumption sensors.

### Notifications
- Added an automation blueprint for mobile push notifications.
- Notifications are triggered when the reservoir volume falls below the configured threshold.
- Prevents repeated notifications while the reservoir remains low.
- Automatically re-arms notifications after refilling above the warning threshold.

### Improvements
- Persistent reservoir tracking across Home Assistant restarts.
- Automatic handling of daily consumption counter resets.
- Independent reservoir tracking for each aquarium.
- Added German and English translations.
- Updated documentation and README.

### Compatibility
- No additional reservoir level sensor required.
- Compatible with existing ESPHome daily water consumption sensors.
- Existing ATO pump control and safety mechanisms remain unchanged.
- Reservoir tracking is optional and disabled until configured.

### Important
The reservoir volume is an estimate based on recorded water consumption.
It does not provide physical dry-run protection.

## 0.3.1
- Tolerate TC420 units that accept Play init but do not return its ACK in time.
- After Play-init retries fail, discard delayed ACK packets and send a safe 0% fast-play probe.
- Keep the USB session open when that probe succeeds instead of reconnecting endlessly.
- Expose the diagnostic status `live_play_init_ack_missing` while the fallback path is active.
- No stored TC420 programs are modified.

## 0.3.0
- Added permanent Reef Control bridge mode.
- Added internal Home Assistant API communication using the Supervisor token.
- Added continuous TC420 fast-play keepalive.
- Added automatic USB session recovery.
- Added stale Home Assistant data protection.
- SEA WATER profile exposes channels 1-4 only.
- TC420 channel 5 is permanently held at 0% in bridge mode.
- Kept the previous one-shot diagnostic mode when bridge mode is disabled.
- Stored TC420 programs remain untouched.

## 0.2.2
- Fixed PyUSB Interface compatibility.
- Added endpoint diagnostics.
- Kept retry and timeout handling.

## 0.2.1
- Added USB settle delay and retry handling.

## 0.2.0
- Added guarded TC420 fast-play output test.
