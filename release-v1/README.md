# Condition Monitoring V1.0 release candidate

Baseline v0.11.3 is the tested release. The candidate preserves all existing FFT, GMF, BMF, prognosis, raw and TDMS/CSV recording, timestamp playback, file rotation, startup branding and LabVIEW CSV integration. UI and application version are 1.0.0; the release tag is v1.0.0-rc.1 pending qualification.

## Features
- Four local roles. Administrator creates, edits, disables, deletes and resets other users. Existing single account migrates as administrator; initial enrollment remains local. No embedded default password. New/reset accounts change their temporary password. Passwords use salted PBKDF2-SHA256; authorization checks are server-side. Local account audit is bounded and not tamper-proof. Windows user accounts are the security boundary; do not expose the HTTP listener.
- Top navigation is default, optional side menu remains. 
- Fixed Program Files/Dynaspede/ConditionMonitoring installation, Start menu and optional desktop shortcut, uninstaller, upgrade in place. Existing %LOCALAPPDATA%/CMMonitorWeb user profile is retained. No silent deletion of recordings. External NI DataSocket and WebView2 prerequisites are not bundled. Unsigned until an authorized signing certificate is available.
- Drivetrain calculator: external mesh, symmetric differential, simple planetary (validated standard geometry) and measured-relative mesh. For nonstandard/profile-shifted planetary geometry, use verified drawings and actual relative speed; no invented tooth correction. This calculator does not auto-configure live GMF models.
- Contextual per-channel vibration alarms in g RMS, configurable gear/RPM/load ranges via stable telegram IDs. Alarm transitions, acknowledgment, bounded in-session history and optional CSV recording; no rig control or safety shutdown. Acknowledgment after the session ends is in local account audit, not appended to closed recording.
- Triangular RPM sweep simulator, configurable period and range, simulated source only. 
- Historical TDMS display units on timestamp playback. Native recording values unchanged; older historical/advanced and peak inspection pages retain native units.
- Continuous 60-second simulator recording check; longer run command from reconstructed source: python tests/endurance.py --seconds 86400 --output <local-folder> (259200 for 72 h). Reserve adequate free space: raw six-channel double waveform alone is roughly 41.5 GB per 24 h before overhead/other streams. Run hardware tests separately.

## Release gate
Existing functional and security tests, new role enforcement and browser UI tests, gear/alarm/sweep checks, continuous recording, dependency scan, icon/splash/EXE tests, installer fresh install/reinstall/uninstall checks and asset checksums. Release is published only after CI passes. No claim of completed tests until the actual CI result.

## Still required for production
Actual rig and NI DataSocket/CSV integration, hardware network loss/recovery, disk-full/power loss qualification, 24/72 h tests with sustained resource trend analysis, actual transmission/AGB/axle planetary and differential GMF integration, physical acquisition channel control in LabVIEW, complete historical/advanced/peak-inspection units, native WebView2 deployment visual validation, Authenticode signing, security review of local ACLs and acceptance criteria. Order tracking/order analysis/speed spectrum and validated RUL remain intentionally excluded. This candidate is not a machine safety system or a production certification.