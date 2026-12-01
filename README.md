# Condition Monitoring V0.4

Windows x64 desktop build candidate. V0.3 source archive provides the engine, acquisition, recorder and simulator. V0.4 UI overlay provides modern_app.py and GUI regression tests. Extract both archives into the same folder (V0.3 first). Run modern_app.py, not app.py, for the updated UI. Windows Actions tests both interfaces before packaging modern_app.py as ConditionMonitoring.exe.

V0.4: 15 pages, six simultaneous FFTs, overlay, single channel, per-channel visibility, frequency range, peak markers, freeze display, power/PSD/envelope, time/RPM trends, light/dark, separate GMF/BMF, FFT settings, TDMS and prognosis logging pages, channel labels and model definition editors. The full 50 ms telegram drives Prognosis A/B; live DataSocket remains to be validated. Advanced order analysis and planetary kinematics are not implemented. Sensor labels and channel visibility are not hardware enable controls; all six channels are acquired. Master definitions use JSON editors. The simulator default mesh and bearing configuration is illustrative.

Download the Windows artifact from a successful Actions run. Keep the complete ConditionMonitoring folder together.