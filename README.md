# Condition Monitoring V0.7 — Windows desktop

**[Download latest Windows release](https://github.com/Robokks/Condition-Monitoring/releases/latest)** · [All releases](https://github.com/Robokks/Condition-Monitoring/releases) · [Build results](https://github.com/Robokks/Condition-Monitoring/actions)

Download `ConditionMonitoring-Windows-x64.zip`, extract it, and run `ConditionMonitoring/ConditionMonitoring.exe`. Keep the entire application directory together. The filename and application folder remain unchanged across versions. Microsoft WebView2 Runtime is required; NI DataSocket components are required for hardware acquisition.

## Features

Python DSP engine and native WebView2 desktop shell; local login; simultaneous six-channel vibration and FFT monitoring, configurable multi-channel telegram trends, Prognosis A/B, power/PSD, GMF and BMF expected-frequency markers, graphical multiple-model libraries, logging, sensor mapping and plot properties. V0.7 adds viewport-fit layouts, independent table scrolling and resize regression checks.

## Build and release

Windows Actions extracts the verified V0.3 and V0.5 source archives, applies the V0.6 and V0.7 overlays, runs functional tests, TDMS readback, browser GUI regression and EXE server startup verification. A successful build publishes a versioned GitHub Release containing the Windows application ZIP and SHA256 checksum. Increment `RELEASE_TAG` in the workflow for each future release. Previous releases remain available.

Live NI DataSocket hardware validation, native WebView2 visual validation and production endurance/security certification remain pending. Prognosis is not a validated remaining-life prediction.
