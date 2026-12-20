import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

src_ca2 = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(src_ca2)
count, entries = eventmod.parse_archive(data)

car_folders = set()
for e in entries:
    idx, h, off, stored, size, name_off, hdr, name = e
    if name.startswith('cars\\') and '\\tooldata.xml' in name:
        folder = name.split('\\')[1]
        car_folders.add(folder)

print('Found', len(car_folders), 'cars')
prices = []
for car in sorted(car_folders):
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, name = e
        if name == 'cars\\' + car + '\\tooldata.xml':
            raw = data[off:off+stored]
            xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            m = re.search(r'<Car\b[^>]*Price="(\d+)"', xml)
            if m:
                prices.append((int(m.group(1)), car))
            break

prices.sort()
with open(r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\car_prices_sorted.txt', 'w') as f:
    for price, car in prices[:50]:
        f.write(car + ': ' + str(price) + '\n')
        print(car + ': ' + str(price))