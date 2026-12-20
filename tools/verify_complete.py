import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

src = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(src)
count, entries = eventmod.parse_archive(data)

# Check a few more cars to ensure they have P0-P3
test_cars = ['porsche911gt2', 'datsun240z', 'mercedescl65', 'mclarenf1slr', 'volvos60r', 'toyotagt1', 'amvanquish', 'porsche550', 'hennesseyviper', 'mazda3hatch']

for car_name in test_cars:
    for e in entries:
        if e[7] == 'cars\\' + car_name + '\\tooldata.xml':
            idx, h, off, stored, size, name_off, hdr, name = e
            raw = data[off:off+stored]
            xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            print('=== ' + car_name.upper() + ' ===')
            for cat in ['FrontBumper', 'RearBumper', 'Wing', 'SideSkirt']:
                cat_match = re.search(r'<'+cat+r'>(.*?)</'+cat+r'>', xml, re.DOTALL)
                if cat_match:
                    content = cat_match.group(1)
                    levels = re.findall(r'<P(\d+)\b', content)
                    print('  ' + cat + ': ' + ', '.join(['P'+l for l in levels]))
                else:
                    print('  ' + cat + ': MISSING')
            print()
            break