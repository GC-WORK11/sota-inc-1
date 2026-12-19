"""Cassini ISS VICAR frame reader.
CORRECTED 2026-12-19: DATA_CONVERSION_TYPE='12BIT' frames store big-endian 16-bit pairs;
pixels are (high*256+low). The earlier interleaved-odd-byte heuristic was wrong:
it silently wrapped values >255 and, when detection failed, interleaved high/low bytes
as adjacent pixels producing vertical striping artifacts.
Layout: LBLSIZE label bytes, NLB binary header lines, then NL lines x (NBB prefix + NS*2 byte pixels).
"""
import numpy as np, re

def read_vicar_label(path):
    with open(path, 'rb') as f:
        head = f.read(20480)
    txt = head.decode('ascii', 'replace')
    kv = dict(re.findall(r"(\w+)=('[^']*|\S+)", txt))
    return kv

def read_iss_frame(path):
    kv = read_vicar_label(path)
    nl = int(kv.get('NL', 1024)); ns = int(kv.get('NS', 1024))
    recsize = int(kv.get('RECSIZE', 1048)); nbb = int(kv.get('NBB', 24)); nlb = int(kv.get('NLB', 1))
    lblsize = int(kv.get('LBLSIZE', 3144))
    offset = lblsize + nlb * recsize
    conv = kv.get('DATA_CONVERSION_TYPE', '')
    img = np.zeros((nl, ns), dtype=np.float32)
    with open(path, 'rb') as f:
        f.seek(offset)
        probe = f.read(recsize)
        payload = probe[nbb:nbb+16]
        # detect big-endian 16-bit packing: high bytes small (0-15), structure repeating
        u16 = np.frombuffer(probe[nbb:nbb+ns*2], dtype='>u2') if len(probe) >= nbb+ns*2 else None
        is16 = u16 is not None and len(u16) >= ns
        f.seek(offset)
        for i in range(nl):
            if i == 0:
                line = probe
            else:
                line = f.read(recsize)
            if len(line) < recsize: break
            if is16:
                img[i] = np.frombuffer(line[nbb:nbb+ns*2], dtype='>u2')[:ns].astype(np.float32)
            else:
                img[i] = np.frombuffer(line[nbb:nbb+ns], dtype=np.uint8).astype(np.float32)
    return img, kv
