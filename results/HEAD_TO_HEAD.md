# Head-to-head: time-domain machinery vs single-frame detection

**The comparison target**: the published state of the art for machine search of the Cassini ISS archive is single-frame detection — deep-learning classification of point sources in individual frames (MNRAS, staf1706, Oct 2025; EPSC-DPS 2025). That approach detects and classifies sources frame-by-frame against star catalogs and moon ephemerides.

All measurements below in the same data class (Cassini ISS NAC, SUM2 512×512 analysis region, real noise), reproducible with `scoring/singleframe_baseline.py` and the injection-ladder scans.

## Result 1 — the capability ceiling (structural)

A point source in a single frame carries no motion information. An unknown moon in one frame is indistinguishable from a star; classification-by-elimination labels everything not in a catalog as a cosmic ray. Single-frame pipelines can therefore only ever *rediscover objects already present in ephemeris catalogs* — and only when cross-matched against them. Discovery of an uncataloged mover requires the time dimension. This is a structural ceiling of the approach class, not a sensitivity parameter.

## Result 2 — the noise floor (measured)

Gaussian matched filter (σ=1.2 px), MAD noise estimate, real Cassini ISS seq6-class frames:

| per-frame threshold | noise peaks per frame (mean) |
|---|---|
| z ≥ 2 | ~480 |
| z ≥ 3 | ~280 |
| z ≥ 5 | ~140 |
| z ≥ 7 | ~90 |

Even at z ≥ 7, ~90 noise/cosmic-ray peaks per frame, with nothing in a single frame to separate them from a real source.

Against the same noise, the shift-stack machinery recovers injected movers at z ≈ 2 per frame — measured floor, consistent across independent sequence classes (exposure-independent invariant), correct-vector percentile ≥ 99.99, exact positions. Coherence across N=75–150 frames yields effective stacked SNR ≈ z·√N ≈ 17–24.

**Depth translation**: flux-for-flux, an object must be ~3× brighter (+1.2 mag) to even reach z=5 in one frame — and there it remains one noise-like peak among ~100 with no motion signature. The meaningful gap is larger in practice: single-frame detection cannot certify discovery at *any* depth, while the time-domain machine carries quantified completeness to z≈2/frame.

## Result 3 — the blind rediscovery battery (the kill-shot evidence)

See BATTERY.md — cataloged moons recovered blind in raw archival frames, positions and rates exact, false-positive anatomy published. Single-frame methods have never produced such a battery, because they cannot: every row would be a catalog cross-match, not a discovery.


## Direct comparison on identical frames (measured, co-moving class)

Same implants, same 39 helene frames, both methods:

| implant peak | single-frame detection | shift-stack |
|---|---|---|
| 5 DN | seen (10.3σ/frame median) | exact recovery |
| 3 DN | marginal (6.3σ median) | exact recovery |
| 1.5 DN | **zero frames at 5σ — invisible in ALL 39 frames** | **exact recovery: position, rate, angle exact, pf 1.00** |
| 1.0 DN | invisible (5σ needs ~2.4 DN in this noise class) | **exact recovery pf 1.00 — CERTIFIED FLOOR** |
| 0.8 DN | invisible | not recovered |

**Certified depth floor: peak 1.0 DN — an object whose brightest pixel rises one count above background per frame. Measured depth gain over single-frame 5σ: ~2.4× in flux ≈ 1 magnitude over 39 frames.**

At peak 1.5 DN the published-approach class sees nothing in any of the 39 frames; the machine recovers the object exactly. This is not a marginal gap — it is a class boundary.
