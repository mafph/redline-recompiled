import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib
import re

# Check original vs mod for tvr_tuscan, ferrarienzo, lotuselise
src_orig = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2'
src_mod = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2'

data_orig = eventmod.unpack_ca2(src_orig)
count_orig, entries_orig = eventmod.parse_archive(data_orig)

data_mod = eventmod.unpack_ca2(src_mod)
count_mod, entries_mod = eventmod.parse_archive(data_mod)

test_cars = ['tvr_tuscan', 'ferrarienzo', 'lotuselise']

for car_name in test_cars:
    print('=== ' + car_name.upper() + ' ===')
    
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
    
    for cat in ['FrontBumper', 'RearBumper', 'Wing', 'SideSkirt']:
        print('  ' + cat + ':')
        
        # Original
        if orig_xml:
            cat_match = re.search(r'<'+cat+r'>(.*?)</'+cat+r'>', orig_xml, re.DOTALL)
            if cat_match:
                content = cat_match.group(1)
                print('    ORIGINAL:')
                for m in re.finditer(r'<P(\d+)\b[^>]*>(.*?)</P\1>', content, re.DOTALL):
                    level = m.group(1)
                    level_xml = m.group(0)
                    file_match = re.search(r'File="([^"]*)"', level_xml)
                    file_val = file_match.group(1) if file_match else "N/A"
                    name_match = re.search(r'Name="([^"]*)"', level_xml)
                    name_val = name_match.group(1) if name_match else "N/A"
                    parts_match = re.search(r'<Parts\b[^>]*\sP\d+="([^"]*)"', level_xml)
                    parts_val = parts_match.group(1) if parts_match else "N/A"
                    print('      P' + level + ': File=' + file_val + ', Name=' + name_val + ', Part=' + parts_val)
            else:
                print('    ORIGINAL: MISSING')
        
        # Mod
        if mod_xml:
            cat_match = re.search(r'<'+cat+r'>(.*?)</'+cat+r'>', mod_xml, re.DOTALL)
            if cat_match:
                content = cat_match.group(1)
                print('    MOD:')
                for m in re.finditer(r'<P(\d+)\b[^>]*>(.*?)</P\1>', content, re.DOTALL):
                    level = m.group(1)
                    level_xml = m.group(0)
                    file_match = re.search(r'File="([^"]*)"', level_xml)
                    file_val = file_match.group(1) if file_match else "N/A"
                    name_match = re.search(r'Name="([^"]*)"', level_xml)
                    name_val = name_match.group(1) if name_match else "N/A"
                    mfr_match = re.search(r'mfr="([^"]*)"', level_xml)
                    mfr_val = mfr_match.group(1) if mfr_match else "N/A"
                    parts_match = re.search(r'<Parts\b[^>]*\sP\d+="([^"]*)"', level_xml)
                    parts_val = parts_match.group(1) if parts_match else "N/A"
                    print('      P' + level + ': File=' + file_val + ', Name=' + name_val + ', mfr=' + mfr_val + ', Part=' + parts_val)
            else:
                print('    MOD: MISSING')
        print()