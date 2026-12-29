from pathlib import Path
import struct, zlib, re

raw = open(str(Path(__file__).resolve().parents[1] / 'game/media/cabs/Mega.ca2'), 'rb').read()

# decompress chunks
pos = 0
data = b''
while pos < len(raw) and raw[pos:pos+1] == b'\x78':
    z = zlib.decompressobj()
    u = z.decompress(raw[pos:])
    used = len(raw) - pos - len(z.unused_data)
    pad = len(z.unused_data) - len(z.unused_data.lstrip(b'\0'))
    data += u
    pos += used + pad

print(f'decompressed: {len(data)} bytes')

# Search for various XML patterns
patterns = [
    b'<?xml',
    b'<RarityRegion',
    b'<rarityregion',
    b'<Car',
    b'<car',
    b'<Vehicle',
    b'<?xml version',
    b'xml version',
    b'<Region',
    b'<region',
]

for pat in patterns:
    positions = []
    start = 0
    while True:
        p = data.find(pat, start)
        if p == -1:
            break
        positions.append(p)
        start = p + 1
    if positions:
        print(f'{pat.decode()}: {len(positions)} occurrences at {[hex(p) for p in positions[:20]]}')

# Show hex around the first <Car or similar if found
for pat in [b'<Car', b'<car', b'<?xml', b'<Region']:
    for m in re.finditer(pat, data):
        p = m.start()
        print(f'\n--- {pat.decode()} at 0x{p:06X} ---')
        print(data[p-32:p+128])
        break

PYEOF
