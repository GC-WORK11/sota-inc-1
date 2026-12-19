# SOTA Inc-1

*the cassini-moon-bench project — benchmark name retained below*

**The first public benchmark for moving-object discovery in archival spacecraft imagery.**
Raw NASA Cassini ISS pixels in, detection list out — scored blind against cataloged moons of Saturn, with quantified depth floors and a measured head-to-head against the published state of the art.

Every number in this repository is reproducible: the input data is public (NASA PDS / OPUS), the pipeline is in `pipeline/`, the scoring is mechanical (`scoring/`), and the exact target frame lists are frozen in `targets/`.

## What is being measured

A discovery machine for solar-system small bodies must answer one question: *pointed at raw archival data it has never seen, with no ephemeris and no human guidance, does it find the moons that are provably there — and nothing else?*

This benchmark operationalizes that question:

1. **Blind rediscovery battery.** N sequences targeting cataloged moons (Prometheus, Janus, Pandora, Anthe, and the ring-embedded hard tier Pan/Daphnis/Atlas), scanned with zero ephemeris input. Scored: recovered yes/no, position error, rate error, false positives surviving the full forensic gate chain.
2. **Depth floors by injection.** Synthetic movers injected into the real data at a magnitude ladder; the completeness floor is where recovery breaks. We measure the floor as a per-frame signal-to-noise ratio — it is exposure-independent at z ≈ 2 per frame, a measured invariant of the shift-stack method.
3. **Head-to-head against single-frame detection** — the approach class of the published state of the art for this archive (MNRAS, Oct 2025: deep-learning classification of sources in individual Cassini ISS frames). Measured in the same data, same noise. Two results, both structural:
   - **Capability ceiling**: single-frame detection cannot discover uncataloged movers at any depth. A point source in one frame carries no motion information; an unknown moon is indistinguishable from a star, and classification-by-elimination labels everything unknown as a cosmic ray. Only time-domain machinery can discover.
   - **Noise floor**: even at z ≥ 7 per frame, ~90 noise/cosmic-ray peaks per frame (512² region, matched-filtered) — single-frame detection is noise-dominated at every usable threshold. Shift-stack machinery in the same data recovers movers at z ≈ 2 per frame because coherence across tens-to-hundreds of frames separates motion from noise (effective stacked SNR ≈ z·√N).

## Noise-class taxonomy — a benchmark that knows its own hard regime

Moon-targeted archival sequences are not one data class. This benchmark triages every sequence before scanning and reports the class with every row:

| class | signature | status |
|---|---|---|
| dark-sky inertial/partial | moon sweeps against sparse star field | standard certified pipeline |
| moon-tracked | moon pinned near-stationary all sequence | mover-scan inapplicable by geometry; co-moving-frame machinery instead |
| ring-plane | ring bands fill FOV, artifacts flood naive scans | scannable after per-frame high-pass (validated, see below) |
| fast curved movers | apparent rates up to hundreds of px/hr, curved arcs | requires short segments + linkage; rate×segment-length must keep mover in-frame |

**Ring-plane preprocessing, validated**: subtracting a Gaussian-smoothed copy (σ=8px) of each registered frame collapses the artifact population (97%→15% of peaks passing coherence gates in worst-class ring-glow data) with exact injection recovery (dx=0, correct-vector percentile 99.9999). Certified envelope: rates 4–63 scan-units (≈15–233 px/hr at 0.27″/px) in ring-glow class, wider in dark-sky.

## Results

Results land in `results/` as they complete — each row carries its scan outputs, the injection-validation summary, and the forensic-gate verdicts. See `results/BATTERY.md`.

## Reproduce

```
# 1. download the frozen target frame lists (public NASA PDS URLs)
# 2. build a registered series:  python pipeline/build_series_template.py
# 3. scan blind:                 python pipeline/scan_night_chan.py manifest.json run1 out/ none
# 4. validate depth:             python pipeline/scan_night_chan.py manifest.json inj out/ 21 63 290
# 5. score:                      python scoring/score_battery.py --peaks out/run1_peaks.csv --truth truth.csv
```

## Honesty contract

- No ephemeris input anywhere in the detection pipeline. Ground truth is measured in-frame after scanning.
- Negative results are published with their depth floors — a search machine must prove it can see before its nulls mean anything.
- False positives are published with their artifact class. The forensic gate chain (shift-stack compactness, bright-star proximity veto, flux continuity, coherence floors) is part of the artifact.
- Where a scan is exploratory beyond the injection-validated envelope, the row says so.
