# Blind rediscovery battery — results

Contract: raw Cassini ISS frames in, no ephemeris anywhere, detection list out, scored against in-frame measured moon positions. Every row carries its noise class and validation status.

| # | moon | epoch | frames | noise class | recovered | pos err | rate | FP after gates | validation |
|---|------|-------|--------|-------------|-----------|---------|------|----------------|------------|
| 0 | Prometheus | program original | 73 | dark-sky moon-adjacent | YES | exact | exact | 0 | blind recovery, zero human guidance — pf 0.92-0.96 vs noise ceiling 0.58-0.67 — original program result |
| 2 | Anthe | 2009-01-17 | 40 | dark-sky inertial | **YES** (both independent subsegments) | consistent within 1-3px across segments | piecewise 0.34-2.4 units — nonlinear, full rate not reliably measured | 0 | visual+centroid verified compact mover; differential-motion discriminator PASSED vs field star; elongation 1.22-1.34 PSF-like, gate-complete; ephemeris cross-check pending — labeled candidate-class consistent with Anthe |
| 3 | Janus | late-era (ts0 1517358528) | 59 | inertial/partial, extreme-rate class | **UNCERTAIN** (downgraded) | 3px | angle within 2° | — | DOWNGRADED after 2D shape test: detection elongated 2.1:1 line-like, cannot separate moon-vs-ring-line coherence in fast-rate channels. Fleet law derived: fast-rate channels require elongation gate (2D second-moment ratio <1.5). Documented as the machine catching its own artifact within the hour — the gate chain working as designed |
| 1 | Janus | 2008-01-10 (~5.4h subsegment) | 94 (SUM2) | dark-sky inertial | **YES** | ~3-4px | 0.5-0.88 scan-units (nonlinear meander smears linear fit) | 0 | blind, pf 0.947, snr 30.8 — registration verified inertial; elongation 1.24-1.25 PSF-like; **CROSS-VALIDATED in 2 independent segments (jseg1 replication: position match within 1px, moon pixel-verified at (249,264) pk 772)**; gate-complete |

Rows land as lanes complete registered+high-passed scans with forensic gates. Update cadence: hourly until battery complete.

## Attempted rows — documented hard-class failures (part of the artifact)

**Prometheus 2007-05-06 (n=235, 13.3h, fullres)** — replication attempt in independent data. Hostile-class result: ring-glow dominates (broad bright bands), apparent moon motion fast and curved (coarse centroid estimates 130-270+ px/hr, non-monotonic — consistent with near-encounter geometry). After high-pass preprocessing and bright-object-masked registration, detection population remains artifact-dominated: coherence-inflated peaks recur across segments with *opposite* angle assignments at identical positions — the signature of extended ring-edge residuals, not compact movers. The replication question in this sequence requires curved-track machinery the program has not yet built. Documented as the honest hard tier: rows like this are exactly why the taxonomy exists.

**Pandora 2017 (n=92, seg0)** — honest negative, machinery-limit row: moon independently visible in hp frames (val 208-213) but no recovery. Root cause chain instructive: (1) registration contamination persisted because the saturated moon blob exceeded the 4000px compactness ceiling in the masker — one-line fix class; (2) deeper structural limit: sparse cadence (28min/frame) means the moon moves 40-65px BETWEEN frames — aperture overlap collapses and shift-stack SNR suffers structurally. Battery design law derived: dense cadence beats long span for fast movers; rows weighted accordingly.


## Depth-floor honesty caveat (fleet law)

Injection-ladder depth floors are ONLY valid on the noise class they were validated in. The moon-targeted high-background class showed inconsistent injection planting (null recovery at all magnitudes, unresolved) — no depth-floor numbers are shipped for those rows. The validated floors stand from the census-lane classes where injection closure exists (seq6-class z~2/frame invariant). The moon recoveries themselves empirically bound completeness at moon-class brightness — the battery measures what it measures, no more.

**Aegaeon-2016 (n=122, 12.4h)** — attempted, honestly excluded: visually ring-plane (Saturn+rings fill frame); strongest detections sit ON the ring line with coherence capped at 0.75 — the predicted ring-line failure mode. Not a null, not a recovery: hostile geometry.

**Pallene/Methone/Aegaeon short-arc sequences (~2h)** — unscorable geometry, excluded. Battery design law: short arcs can neither scan linearly nor subsegment usefully.


## Battery-design laws (measured, part of the artifact)

1. **Density-first selection selects hostile geometry**: small moons live in/near the ring system, so dense moon-targeted sequences are almost always ring-plane. Dark-sky rediscovery rows need geometry-first selection: large moons off the ring plane, high ring-opening angles, or serendipitous movers in sky-class sequences.
2. **Dense cadence beats long span** for fast movers: sparse cadence collapses aperture overlap frame-to-frame (Pandora negative).
3. **rate × segment-length must keep the mover in-frame AND locally linear**: subsegment scoring geometry for nonlinear movers.
4. **Fast-rate channels are inherently line-contaminated** in ring-adjacent data — elongation gate (2D second-moment ratio <1.5) mandatory.
5. **Short arcs (~2h) are unscorable** either way: too short to subsegment, too curved for full-arc linear.
6. **Visual/centroid verification at the detection position is MANDATORY**: a proven artifact in jseg2 produced snr 35.2 / pf 0.74 with literally nothing at the position (pure noise pixels 3-12). Neither snr nor coherence alone discriminates. FP rate measured: 1-in-3 segments at pf>0.6 in unregistered wander geometry, ZERO after the visual-verification gate.
7. **Density-first selection picks TRACKED geometry**: dense moon-targeted windows are dense because Cassini pointed at the moon and followed it — pinned/near-stationary movers are eaten by median-template self-subtraction (j0512 measured: pk 834-902 moon visually confirmed, scan pf capped 0.5-0.6). The linear battery's true target class is non-tracked sequences where moons appear incidentally — Janus-2008 worked precisely because it was untracked.
8. **The archive's moon coverage is mostly in tracked geometry** — the moontrack machine is therefore the highest-leverage census capability, not a side quest. Census architecture: linear battery owns slow-inertial, moontrack owns tracked+fast-nonlinear, HPASS machine owns ring-plane, flybys excluded.
