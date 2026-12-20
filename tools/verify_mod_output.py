import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

src = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(src)
count, entries = eventmod.parse_archive(data)

for car_name in ['tvr_tuscan', 'ferrarienzo', 'nissanskyline', 'eagletalon', 'lotuselise', 'acuransx', 'nsx', 'mazda_rx7', 'hondacivicsi94']:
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
                    print('  ' + cat + ':')
                    for m in re.finditer(r'<P(\d+)\b[^>]*File="([^"]*)"', content):
                        print('    P' + m.group(1) + ': File=' + m.group(2))
                    for m in re.finditer(r'<P(\d+)\b[^>]*>(?:(?!</P).)*?</P\1>', content):
                        if 'File=' not in m.group(0):
                            print('    P' + m.group(1) + ': (no File attr)')
            print()
            break