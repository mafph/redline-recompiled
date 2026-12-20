import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

# Check original vs mod for cars that should be preserved
src_orig = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2'
src_mod = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2'

data_orig = eventmod.unpack_ca2(src_orig)
count_orig, entries_orig = eventmod.parse_archive(data_orig)

data_mod = eventmod.unpack_ca2(src_mod)
count_mod, entries_mod = eventmod.parse_archive(data_mod)

for car_name in ['nissanskyline', 'eagletalon', 'acuransx', 'nsx', 'mazda_rx7', 'hondacivicsi94']:
    # Find in original
    orig_xml = None
    for e in entries_orig:
        if e[7] == 'cars\\' + car_name + '\\tooldata.xml':
            idx, h, off, stored, size, name_off, hdr, name = e
            raw = data_orig[off:off+stored]
            orig_xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            break
    
    # Find in mod
    mod_xml = None
    for e in entries_mod:
        if e[7] == 'cars\\' + car_name + '\\tooldata.xml':
            idx, h, off, stored, size, name_off, hdr, name = e
            raw = data_mod[off:off+stored]
            mod_xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            break
    
    if orig_xml and mod_xml:
        print('=== ' + car_name.upper() + ' ===')
        for cat in ['FrontBumper', 'RearBumper', 'Wing', 'SideSkirt']:
            orig_match = re.search(r'<'+cat+r'>(.*?)</'+cat+r'>', orig_xml, re.DOTALL)
            mod_match = re.search(r'<'+cat+r'>(.*?)</'+cat+r'>', mod_xml, re.DOTALL)
            if orig_match and mod_match:
                orig_content = orig_match.group(1)
                mod_content = mod_match.group(1)
                if orig_content.strip() == mod_content.strip():
                    print('  ' + cat + ': PRESERVED (identical)')
                else:
                    print('  ' + cat + ': MODIFIED')
                    # Show differences
                    orig_levels = re.findall(r'<P(\d+)\b', orig_content)
                    mod_levels = re.findall(r'<P(\d+)\b', mod_content)
                    print('    Original levels: ' + ', '.join(['P'+l for l in orig_levels]))
                    print('    Mod levels: ' + ', '.join(['P'+l for l in mod_levels]))
            elif orig_match:
                print('  ' + cat + ': REMOVED in mod')
            elif mod_match:
                print('  ' + cat + ': ADDED in mod')
        print()