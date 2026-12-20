import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

src_ca2 = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(src_ca2)
count, entries = eventmod.parse_archive(data)

cars_to_check = ['datsun240z', 'hondacrx', 'toyotatrueno', 'vw_beetle', 'minicooper', 'mazdamiata', 'hondacivicsi94', 'toyotacelica18', 'nissan240sx', 'mazda_rx7']

for car in cars_to_check:
    found = False
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, name = e
        if name == 'cars\\' + car + '\\tooldata.xml':
            found = True
            raw = data[off:off+stored]
            xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            m = re.search(r'<Car\b[^>]*Price="(\d+)"', xml)
            if m:
                print(car + ': Price=' + m.group(1))
            else:
                m = re.search(r'<P0\b[^>]*Price="(\d+)"', xml)
                if m:
                    print(car + ': P0 Price=' + m.group(1))
                else:
                    print(car + ': NO PRICE FOUND')
            break
    if not found:
        print(car + ': NOT FOUND')