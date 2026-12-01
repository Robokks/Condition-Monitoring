# Condition Monitoring V0.5 — Web Desktop

Python signal processing and a native Windows WebView2 shell, with local HTML/CSS/Plotly UI. No remote hosting required. Existing source archives retained for earlier versions.

## Build

Extract the V0.3 base archive followed by the V0.5 UI overlay into the same directory. Run build_web_windows.bat or use the Windows Actions workflow. The V0.4 UI overlay is not required. Windows WebView2 Runtime must be installed; NI DataSocket components are needed for live hardware.

## New interface

Local first-run account creation and login; Time Domain (vibration and multi-channel telegram trends), Prognosis A/B, Frequency Domain (FFT, power/PSD, GMF, BMF with expected-frequency markers), and Configuration (logging path, filename, recording selection, graphical model and bearing libraries, sensor mapping and FFT settings). Plot properties are editable and persisted. Up to two sensors per model, multiple definitions, up to four harmonics. Six channels at 10 kHz; full 50 ms telegram for Prognosis. UI refresh about one second. Plotly bundled offline.

## Verification

45 local Python tests passed; TDMS readback was skipped locally due to unavailable dependency. Browser smoke was blocked locally by administrator policy, so the Windows workflow runs browser regression tests, captures screenshots, requires TDMS test completion, builds the EXE and verifies frozen local server startup. Windows WebView2 rendering and live NI hardware remain unverified. No production security or endurance certification. Prognosis is not a validated remaining-life prediction. See README_WEB.md in overlay for limitations.
