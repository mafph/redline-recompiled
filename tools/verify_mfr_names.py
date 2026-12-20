import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

src = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(src)
count, entries = eventmod.parse_archive(data)

for car_name in ['tvr_tuscan', 'ferrarienzo', 'lotuselise']:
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
                    for m in re.finditer(r'<P(\d+)\b[^>]*>(.*?)</P\1>', content, re.DOTALL):
                        level = m.group(1)
                        level_xml = m.group(0)
                        name_match = re.search(r'Name="([^"]*)"', level_xml)
                        mfr_match = re.search(r'mfr="([^"]*)"', level_xml)
                        wind_match = re.search(r'WindInstabilityScale="([^"]*)"', level_xml)
                        drag_match = re.search(r'DragScale="([^"]*)"', level_xml)
                        name = name_match.group(1) if name_match else "N/A"
                        mfr = mfr_match.group(1) if mfr_match else "N/A"
                        wind = wind_match.group(1) if wind_match else "N/A"
                        drag = drag_match.group(1) if drag_match else "N/A"
                        print('    P' + level + ': Name=' + name + ', mfr=' + mfr + ', Wind=' + wind + ', Drag=' + drag)
            print()
            break