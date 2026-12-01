# Condition Monitoring V0.8 — Windows desktop

**[Download latest verified Windows release](https://github.com/Robokks/Condition-Monitoring/releases/latest)** · [All releases](https://github.com/Robokks/Condition-Monitoring/releases) · [Build results](https://github.com/Robokks/Condition-Monitoring/actions)

Download `ConditionMonitoring-Windows-x64.zip`, extract it, and run `ConditionMonitoring/ConditionMonitoring.exe`. Keep the entire application directory together. Microsoft WebView2 Runtime is required; NI DataSocket components are required for hardware acquisition.

## V0.8 changes

- Floating translucent navigation with 3-second auto-hide, left-edge reveal, pin and icon-only collapse.
- Per-graph context menus for properties, cursor, colors, zoom, pan, auto scale, freeze and PNG export.
- Graphical bearing geometry entry and automatic BPFO/BPFI/BSF/FTF calculation; retained legacy multipliers.
- GMF/BMF measured-peak inspection with expected frequency and tolerance band.
- Up to 1024 DBL telegram parameters, searchable grouped mapping, ordered bulk import, 24 trend views with up to 16 parameters each and four visible trend plots per page.
- Six-channel vibration, FFT, power/PSD, prognosis A/B and TDMS/CSV recording.

## Build and release

Windows Actions extracts the verified V0.3 base archive, V0.5 web source, and V0.8 integrated overlay in that order. It runs Python functional tests, mandatory TDMS readback, browser regression, screenshot capture and frozen EXE server startup verification. A successful build publishes a release with the Windows ZIP and SHA256 checksum. Earlier releases remain available.

Local verification: 54 tests passed, one TDMS test skipped locally (npTDMS unavailable). Browser and Windows verification are required in CI before publishing. Live NI DataSocket hardware testing and native WebView2 visual validation remain pending. No validated remaining-life prediction, production security audit or hardware endurance certification. Bearing geometry assumes a rotating inner race and stationary outer race; actual shaft RPM must be supplied. Simulator data is illustrative.
