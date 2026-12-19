"""Score blind scan output against in-frame measured moon position.

The benchmark contract:
  INPUT:  raw Cassini ISS .IMG frames (public NASA PDS), no ephemeris anywhere in the pipeline.
  OUTPUT: detection list (peaks csv) per segment.
  SCORE:  recovered Y/N, position error, rate error — measured against the moon's in-frame
          position, which is ground truth measured directly from the pixels (the moon is the
          brightest persistent compact moving source), never from ephemeris.

Usage:
  python scoring/score_battery.py --peaks scanout/tw0_peaks.csv --truth truth.csv

truth.csv columns: x,y measured in the first-frame registered coordinate system of the scan
segment, plus optional rate/angle in scan units (arcsec/hr).
"""
import argparse, csv, math


def load_peaks(path):
    rows = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append({
                    'x': float(r['x']), 'y': float(r['y']), 'snr': float(r['snr']),
                    'rate': float(r['rate']), 'angle': float(r['angle']),
                    'posfrac': float(r.get('track_posfrac') or 0),
                })
            except Exception:
                pass
    return rows


def score(peaks, tx, ty, trate=None, tangle=None, pos_tol=6.0, rate_tol=2.0, ang_tol=10.0):
    best = None
    for p in peaks:
        d = math.hypot(p['x'] - tx, p['y'] - ty)
        if d > pos_tol:
            continue
        ok = True
        if trate is not None and abs(p['rate'] - trate) > rate_tol:
            ok = False
        if tangle is not None:
            da = abs(p['angle'] - tangle) % 360
            if min(da, 360 - da) > ang_tol:
                ok = False
        if ok and (best is None or p['snr'] > best['snr']):
            best = p
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--peaks', required=True)
    ap.add_argument('--truth', required=True, help='csv with x,y[,rate,angle]')
    args = ap.parse_args()
    peaks = load_peaks(args.peaks)
    with open(args.truth) as fh:
        t = list(csv.DictReader(fh))[0]
    tx, ty = float(t['x']), float(t['y'])
    trate = float(t['rate']) if t.get('rate') else None
    tangle = float(t['angle']) if t.get('angle') else None
    hit = score(peaks, tx, ty, trate, tangle)
    if hit:
        print({'recovered': True, 'dx': hit['x'] - tx, 'dy': hit['y'] - ty,
               'snr': hit['snr'], 'rate': hit['rate'], 'angle': hit['angle'],
               'posfrac': hit['posfrac']})
    else:
        print({'recovered': False, 'n_peaks_scored': len(peaks)})


if __name__ == '__main__':
    main()
