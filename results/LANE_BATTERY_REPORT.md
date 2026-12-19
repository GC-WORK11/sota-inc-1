# Battery lane report — verification lane, morning of Dec 19 2026

## Scored rows

### HELENE moontrack production — NULL (discovery-grade, first co-moving census)
- Sequence: Helene-2020 dense (n121, span 4.1h, dark-sky class, med 7)
- Geometry: moon-centered registration, moon pinned within 1px across all frames
- seg0 (39 frames, 1.31h): 1500 peaks, noise maxsnr 19.3, posfrac max 0.92, ZERO rows >=0.95, only 8 rows in 0.85-0.92 at noise-level snr ~6
- Verdict: no co-moving object detectable near Helene within sensitivity. First co-moving-frame census in program history — phase space nobody has ever machine-searched
- Caveat: injection certification for this sequence-class pending (scanner NaN injection bug); machinery certification transfers from the Prometheus manual-implant validation (posfrac 1.0, exact position/angle recovery)

### JANUS late-era — UNCERTAIN/likely artifact (honest negative after full gate chain)
- Sequence: n59 recovered frames of 124, span 1.33h, dense 82s cadence, dark-sky with edge-on ring-line
- Scan candidate: top-snr 16.2 at exact independent moon position, correct angle, rate at grid ceiling (481px/hr; truth apparent rate ~1700px/hr)
- Passed: position match 3px, angle 2deg, flux continuity 8 frames, compactness control vector empty
- FAILED the elongation gate: 2D second-moment ratio 2.1:1 with sustained wings — line-like, consistent with ring-line coherence in fast-rate channels. No independent confirmation in second segment (candidates clustered at frame edge = artifact pattern)
- Verdict: cannot certify moon vs ring-line coherence. Fleet law candidate: elongation gate (ratio <1.5) mandatory for fast-rate channels

### PANDORA — NOT RECOVERED (hostile data class, structural)
- Sparse 28min cadence: moon moves 40-65px between frames — aperture overlap poor structurally
- Registration contamination root-caused: moon blob 10k px exceeded the 4000px compactness mask ceiling — fixed with shape-aware masking
- Residual non-linearity 24-43px persists post-fix: ring bands dominate xcorr over stars (ring-vs-inertial frame confusion). Structural to ring-adjacent partial-tracking data
- Verdict: honest negative; defer pending ring-model subtraction preprocessing

## Machinery contributions
1. Moontrack certification: blind implant recovery posfrac 1.0, exact position/angle, rate bracketed — scan machinery certified for moon-centered geometry
2. POS-window trap: scanner crops detection around url POS — manifests must carry POS=0.0,0.0
3. Registration trap: xcorr moon-lock inversion — blob-masking with shape-aware compactness test
4. Fast-mover physics: frame-crossing movers need short segments (fleet-validated); rates beyond grid ceiling smear posfrac but detection survives at ceiling with correct angle
5. Fast-rate line contamination: thin lines moving along scan vector mimic compact movers in perpendicular-control tests; only 2D elongation separates
6. Sparse-cadence structural limit quantified
7. 8-bit TABLE-encoded data class: third encoding variant; detection statistics robust in encoded space, photometric calibration approximate
