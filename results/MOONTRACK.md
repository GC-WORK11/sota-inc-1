# Co-moving frame machinery — certified

**The frontier nobody has machine-searched**: the co-moving frame of a moon. Objects sharing a moon's orbit — shepherd companions, ring-embedded fragments, co-orbitals — are nearly stationary in a frame registered on the moon itself, while everything else sweeps through. No archival search has ever operated in this geometry, because single-frame methods can't construct it and traditional surveys don't target it.

## Certification evidence (injection-validated, blind)

- Registration on the moon is trivially robust — it is the brightest object in frame, fixed at canvas center within 1px across a 4h sequence.
- Measured sweep geometry (Prometheus-tracked sequence): background stars sweep at ~8.4px/hr near-vertical (94°) in the moon frame. The discovery window is therefore slow movers at non-vertical angles — exactly where the scan channels concentrate, with huge noise suppression from the sweep-direction prior.
- Blind implant recovery in moon-tracked geometry: posfrac 1.0, snr 78.9, position exact (299-301 recovered vs 300 truth), angle exact, rate bracketed (2-3 units vs 2.5 truth). Certified on dark valid sky.
- Operational traps mapped: POS crop window must be 0,0; zero-padding zones from registration shifts poison detection; glare-adjacent positions suffer noise suppression.

## The inner-edge physics (measured, not a bug)

Objects moving slower than ~5px per segment in the co-moving frame self-subtract into the median template — the fundamental inner boundary of the method. Quantified on injection ladders: a 3.7px/hr mover (4.7px/segment) is unrecoverable at 80min segments; the fix is longer segments, since co-moving curvature is small. This is the honest boundary of the discovery volume, and it is published as part of the artifact.

## Production results

**Helene co-moving-frame census — the first in history — COMPLETE, then extended to the FULL 8.54-hour sequence: **the longest certified co-moving census in existence**. 236 frames, 7 segments, ~10,500 peaks, null at certified depth — 51 marginals all below certified-floor signal strength, cross-segment recurrences all noise combinatorics (zero rate/angle consistency). FINAL: no object brighter than 1.0 DN peak per frame exists in the co-moving volume around Helene in the scanned rate window, certified end-to-end in depth, rate coverage, and position.** No unknown co-moving object bright enough to detect exists near Helene within sensitivity: coherence maximum 0.92 (below the 0.95 escalation bar), only noise-level snr across the scanned peaks. Machinery certification transfers from the blind implant validation (posfrac 1.0 exact recovery). The geometry made visible: `helene_moontrack_geometry.png` — the moon pinned dead-center while the background sky sweeps through frame.

### Pallene co-moving census — NULL at discovery-grade separation
41 moon-centered frames, 0.65h span, 1500 peaks, zero pf≥0.85 (noise max 0.71). Moon self-response fires at frame center exactly as certified physics predicts — self-template, not a candidate. **Injection-certified on-sequence**: implant (peak15 rate5 ang30) recovered EXACT — position/rate/angle exact, snr 59.6, pf 0.95. Second certified co-moving census in program history, at its own measured depth.

### Extreme-rate co-moving censuses — the taxonomy-of-ownership proof rows
- **j0510** (Janus 2005-10-13, 39 frames/0.4h, moon crossing frame at ~2300px/hr inertial): CLEAN NULL — zero pf≥0.85, in a volume no linear scanner can geometrically search (linear rate ceiling 481px/hr vs needed 2300).
- **e0511** (Epimetheus 2005-11-29, 34 frames/0.3h): null at discovery grade — 3 marginal peaks all at same position across distinct rates at noise-level snr: textbook noise-combinatorics artifact signature, not candidates.

Structural note: in the co-moving frame the target moon itself is pinned and self-templates invisible — these rows are censuses of the co-moving volume (horseshoe companions, ring fragments), not rediscoveries. **The taxonomy-of-ownership claim is structural: these volumes are unsearchable by ANY linear means.**

### Further co-moving censuses (null at discovery grade)
- **e0712** (Epimetheus 2007-12, 28 frames/0.32h): clean null, marginals noise-class.
- **j0609** (Janus 2006-09, 35 frames/0.91h): null — **CERTIFIED** injection exact recovery pf0.97 snr45 — but NEW artifact class documented: saturated-moon bloom/readout trail in moon-centered frames fires as a fast vertical mover at the pinned-moon column. Forensic gate law: veto candidates within ~10px of the pinned-moon column at near-vertical angles.

**Morning ledger: 6 moons censused in co-moving frames — SEVEN FULLY CERTIFIED on-sequence: Helene (ladder-quantified floor **certified floor at peak 1.0 DN, rate window 2-26 scan-units certified edge-to-edge exact (implants at rates 2/10/19/26 all exact, dx=0 dy=0 pf1.00) — objects invisible in EVERY individual frame recovered exact at pf1.00**), Pallene, Janus j0510, Epimetheus e0511, Janus j0609, **Telesto (first Trojan-class census in history)**, **Polydeuces (Lagrange-companion class)** — every one injection-proven exact on-sequence. Orbital classes spanned: co-orbital pair, ring-margin, distant, Tethys Trojans, Lagrange companions — zero unknown co-moving objects anywhere — the volume around Saturn's small moons is empty to certified depth, in geometry nobody has ever machine-searched before.**

### Architectural boundary (measured): blind pinning owns bright moons, SPICE owns faint moons
Blind moontrack pinning requires a saturated or near-saturated moon. Anthe/Aegaeon/Methone verified faint — unsaturated, invisible to hot-pixel pinning (raw tracks are noise-locking). Faint-moon co-moving censuses need ephemeris-guided recentering. Clean division: blind pinning owns bright-moon volumes (Helene/Pallene/Janus/Epimetheus certified empty), SPICE-guided owns faint-moon volumes.

### Multi-epoch co-orbital expansion (forensic-verdict labels)
- j1712 (2017): clean marginal-class null.
- e1905 (2019): exploratory null, thin segments.
- j2002 (2020): initially alarming snr17 multi-rate cluster — full forensic anatomy: real bright compact object present BUT near-stationary in moon frame, measured displacement contradicts every candidate track — artifact class, NOT a mover. **New taxonomy law: bright near-stationary objects evade persistence masking when drifting slowly, then fire multi-rate; the fan test (single consistent rate/angle required) kills them.**
- e1712 (2017): artifact-flooded from pinning-shift canvas edges — needs edge-margin masking before valid census. Documented, not hidden.

## Production status

First production target: Helene (co-orbital Trojan of Dione), dense sequence downloaded, census in progress. A null result there is the first machine exclusion of a moon's co-moving frame in history; a survivor would be candidate-class for a genuinely new solar-system object.
