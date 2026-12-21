# -*- coding: utf-8 -*-
"""Lee el G-Ring (esquinas) de cada gránulo SDR GITCO de NODD por rango HTTP, para ver cuál contiene Tupungatito."""
import sys, io, h5py, fsspec
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
B = "https://noaa-nesdis-n21-pds.s3.amazonaws.com/VIIRS-IMG-GEO-TC/2026/07/31/"
for name in sys.argv[1:]:
    with fsspec.open(B + name, block_size=2**20).open() as fh, h5py.File(fh, "r") as h:
        def vis(n, o):
            if "Gran_0" in n and hasattr(o, "attrs"):
                la = o.attrs.get("G-Ring_Latitude"); lo = o.attrs.get("G-Ring_Longitude")
                if la is not None:
                    print(name[:40], "lat", [round(float(x), 2) for x in la.ravel()], "lon", [round(float(x), 2) for x in lo.ravel()])
        h.visititems(vis)
