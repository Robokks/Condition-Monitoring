# Condition Monitoring V0.10

[Latest tested Windows release](https://github.com/Robokks/Condition-Monitoring/releases/latest) · [All releases](https://github.com/Robokks/Condition-Monitoring/releases) · [Build results](https://github.com/Robokks/Condition-Monitoring/actions)

## Windows application

Download ConditionMonitoring-Windows-x64.zip from the desired release, extract it, and run ConditionMonitoring/ConditionMonitoring.exe. Keep the complete application folder together. The folder and executable names remain unchanged. Microsoft WebView2 Runtime is required. NI DataSocket software is required for live acquisition.

## V0.10 source and development

ConditionMonitoring_v010_Review_Source.zip is the complete reviewed source, not an incremental overlay. Extract it into a clean directory. The included docs/ folder contains architecture, requirements, developer/API guidance, UI/UX and test documentation. Earlier archives are retained for reproducibility. CI checks the exact archive SHA256, runs Python and TDMS tests, browser GUI tests and packaged server startup checks before publishing v0.10.0.

Features: configurable workspaces, multi-axis trends, graph context menu, dual and linked cursors, spectrum peak inspection, bearing geometry, optional advanced vibration analysis, historical analysis, persistent telegram IDs, and log rotation. New extensions default to disabled. Supports up to 1024 telegram parameters and six vibration channels at 10 kHz.

Local review: 62 Python tests passed, two TDMS tests skipped locally. Windows CI is required to pass without skipped tests. Native WebView2 visual verification, live NI DataSocket hardware validation and production endurance/security qualification remain pending. Prognosis is not a validated remaining-life prediction.
