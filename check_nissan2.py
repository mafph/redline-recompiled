import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

mod_ca2 = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(mod_ca2)
count, entries = eventmod.parse_archive(data)

for e in entries:
    idx, h, off, stored, size, name_off, hdr, name = e
    if name == 'cars/nissanskyline/tooldata.xml':
        raw = data[off:off+stored]
        xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
        with open(r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\nissan_check2.txt', 'w') as f:
            f.write('=== Nissan Skyline FrontBumper ===\n')
            m = re.search(r'<FrontBumper>(.*?)</FrontBumper>', xml, re.DOTALL)
            if m:
                f.write(m.group(1)[:3000])
            f.write('\n\n=== Nissan Skyline RearBumper ===\n')
            m = re.search(r'<RearBumper>(.*?)</RearBumper>', xml, re.DOTALL)
            if m:
                f.write(m.group(1)[:3000])
        break