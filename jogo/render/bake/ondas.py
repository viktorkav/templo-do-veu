"""Bake a tileable capillary-wave slope field. Run with Blender's Python."""
import struct
import zlib
from pathlib import Path

import numpy as np

rng = np.random.default_rng(137)
size = 512
kx, ky = np.meshgrid(np.fft.fftfreq(size)*size, np.fft.fftfreq(size)*size)
k = np.hypot(kx,ky)
wind = (kx*.82+ky*.57)/np.maximum(k,1.)
spectrum = np.exp(-.5*((k-8.)/4.4)**2)+.26*np.exp(-.5*((k-22.)/8.)**2)
spectrum *= .30+.70*wind**2
phase = np.fft.fft2(rng.normal(size=(size,size)))*spectrum/np.maximum(k,1.)
sx = np.fft.ifft2(1j*kx*phase).real
sy = np.fft.ifft2(1j*ky*phase).real
scale = max(sx.std(), sy.std())
rgb = np.stack([.5+.16*sx/scale,.5+.16*sy/scale,.5+.10*(sx+sy)/scale],axis=-1)
data = np.uint8(np.clip(rgb,0,1)*255+.5)
def chunk(tag, payload):
    return struct.pack(">I",len(payload))+tag+payload+struct.pack(">I",zlib.crc32(tag+payload))
content = b"".join(b"\0"+row.tobytes() for row in data)
header = struct.pack(">IIBBBBB",size,size,8,2,0,0,0)
asset = Path(__file__).resolve().parents[1]/"texturas"/"ondas.png"
asset.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(content,9))+chunk(b"IEND",b""))
