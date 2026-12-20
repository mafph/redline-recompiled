import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

src_ca2 = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(src_ca2)
count, entries = eventmod.parse_archive(data)

# Check a few cars for prices
cars_to_check = ['datsun240z', 'hondacrx', 'toyotatrueno', 'vw_beetle', 'minicooper', 'mazdamiata']

for car in cars_to_check:
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, name = e
        if name == f'cars/{car}/tooldata.xml':
            raw = data[off:off+stored]
            xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            # Find Price in Car tag
            m = re.search(r'<Car\b[^>]*Price="(\d+)"', xml)
            if m:
                print(f'{car}: Price={m.group(1)}')
            else:
                # Check P0
                m = re.search(r'<P0\b[^>]*Price="(\d+)"', xml)
                if m:
                    print(f'{car}: P0 Price={m.group(1)}')
                else:
                    print(f'{car}: NO PRICE FOUND')
            break