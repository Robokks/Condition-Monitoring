# LabVIEW dashboard integration / V0.11.0

The CM application reads only the configured CSV. It never creates, modifies, deletes or acknowledges the command file. LabVIEW is the sole writer. Use a local path or a trusted share with restricted write ACLs. CSV is a snapshot: UTF-8 (BOM accepted), exactly one header and one row, trailing newline. Replace via temporary file and atomic rename. IDs are increasing unsigned integers (0–2^63-1); test IDs and file prefixes are 1–64 ASCII letters, digits, underscore or hyphen. No extension or path in prefix.

Initial snapshot before enabling:
```csv
command_id,test_id,command,file_name
100,T000,STOP,
```
Then replace with:
```csv
command_id,test_id,command,file_name
101,T001,START,GB_Endurance_001
```
At test end replace with:
```csv
command_id,test_id,command,file_name
102,T001,STOP,
```

Set Configuration > LabVIEW Test Control to enabled and choose DataSocket or Simulator. Enable desired recording streams and set the directory separately. Existing first snapshot is never replayed. A fresh ID starts monitoring/recording; matching STOP drains the session. Duplicate IDs have no effect. New START waits for previous session to drain; stop active test before another START. An unmatched STOP is rejected. Missing/malformed files leave current acquisition unchanged and report local error; gaps are displayed. Keep each snapshot visible for at least two seconds; polling is 500 ms, not real-time. No handshake means delivery is not guaranteed, especially across process outages or overwritten snapshots. Do not use this interface for rig safety or motor shutdown. Keep IDs increasing across dashboard restarts; re-arm only while stopped. Manual start/stop disabled in external mode; app shutdown stops acquisition, sign-out does not stop externally controlled test. CSV starts/stops CM session, not the rig. File prefix is captured in the session and recording manifest; recording uses unique timestamped session folders. Logging streams remain user-selectable.

System Monitor shows host CPU, application CPU normalized across logical cores, RAM, recording-volume usage/free space and machine-wide disk throughput. Sampling is independent of DSP/acquisition. No automatic CPU shutdown policy; existing recorder disk reserve protection remains.

Live raw/FFT/GMF/BMF/power/PSD plots support g peak, g RMS, m/s² peak/RMS, mg peak/RMS, dB re 1 g RMS, dB re 1 m/s² RMS and dB re 1 µm/s² RMS. Raw is signed instantaneous acceleration in the corresponding linear unit; RMS summaries convert independently; peak metrics remain linear. RMS line amplitude is peak/sqrt(2) except DC/Nyquist. dB amplitude = 20log10(RMS/reference); power/PSD uses 10log10(power/reference²) per bin or Hz. Zero is undefined in dB and displayed as a gap. 1 g = 9.80665 m/s². FFT coherent-gain corrected line amplitude is not integrated broadband power. Display-only conversion; historical/advanced/peak inspection and native TDMS remain in original documented units. No acceleration integration to velocity or displacement is implied.
