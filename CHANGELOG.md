# Changelog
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
