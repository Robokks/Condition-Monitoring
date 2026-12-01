# Condition Monitoring V0.3

Standalone Python desktop build candidate for LabVIEW DataSocket and offline simulation. The verified source archive is included unchanged. Extract it to view or edit the source and run the local build instructions.

## Windows x64 build
GitHub Actions runs functional tests, TDMS round-trip testing and a simulator GUI smoke test before PyInstaller packaging. Download the ConditionMonitoring-Windows-x64 artifact from a successful Actions run. Extract the package and keep the entire ConditionMonitoring directory together.

## Scope
Six vibration channels at 10 kHz, one second per block; process telegram every 50 ms; FFT, GMF (four harmonics), BMF, power spectrum, configurable windows, recording and basic telegram prognosis. Advanced order/speed analysis is reserved. Full 14-screen integration and live NI DataSocket validation are pending; not production-ready.

Source archive SHA256: 43ef7ea453083388b58946051a08fdf3f80431a40f7d325d7ff93bccd4befe18.
