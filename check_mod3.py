import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

mod_ca2 = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(mod_ca2)
count, entries = eventmod.parse_archive(data)

checked = 0
issues = 0
for e in entries:
    idx, h, off, stored, size, name_off, hdr, name = e
    if 'tooldata.xml' in name and 'physics' not in name and 'non' not in name and 'engines' not in name:
        raw = data[off:off+stored]
        xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
        if 'File="L2" File="L2"' in xml:
            print('DUPLICATE FILE:', name)
            issues += 1
        if re.search(r'<P\d+[^>]*File="[^"]*"[^>]*File="', xml):
            print('DOUBLE FILE ATTR:', name)
            issues += 1
        if xml.count('<Upgrades>') != xml.count('</Upgrades>'):
            print('UNBALANCED UPGRADES:', name)
            issues += 1
        checked += 1
print('Total checked:', checked, 'Issues:', issues)