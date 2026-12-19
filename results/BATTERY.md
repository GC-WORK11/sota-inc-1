# Blind rediscovery battery — results

Contract: raw Cassini ISS frames in, no ephemeris anywhere, detection list out, scored against in-frame measured moon positions. Every row carries its noise class and validation status.

| # | moon | epoch | frames | noise class | recovered | pos err | rate | FP after gates | validation |
|---|------|-------|--------|-------------|-----------|---------|------|----------------|------------|
| 0 | Prometheus | program original | 73 | dark-sky moon-adjacent | YES | exact | exact | 0 | blind recovery, zero human guidance — original program result |
| 1 | Janus | 2008-01-10 (~5.4h subsegment) | 94 (SUM2) | dark-sky inertial | **YES** | ~3-4px | 0.5-0.88 scan-units (nonlinear meander smears linear fit) | 0 | blind, pf 0.947, snr 30.8 — registration verified inertial |

Rows land as lanes complete registered+high-passed scans with forensic gates. Update cadence: hourly until battery complete.
