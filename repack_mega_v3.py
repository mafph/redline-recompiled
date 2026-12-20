import zlib, struct, os

MAGIC = 0xC0C0AAAA

def build_archive_from_extracted(extracted_root, modifications):
    """Build a complete CA2 archive from extracted files"""
    
    # Collect all files
    all_files = []
    for root, dirs, files in os.walk(extracted_root):
        for f in files:
            full_path = os.path.join(root, f)
            rel_path = os.path.relpath(full_path, extracted_root)
            # Convert to backslash paths like original
            rel_path = rel_path.replace('/', '\\')
            all_files.append((rel_path, full_path))
    
    print(f'Found {len(all_files)} files')
    
    # Sort by name for consistent ordering
    all_files.sort(key=lambda x: x[0])
    
    # Build name table
    name_table = bytearray()
    name_offsets = {}
    for name, _ in all_files:
        if name not in name_offsets:
            name_offsets[name] = len(name_table)
            name_table.extend(name.encode('latin-1'))
            name_table.append(0)
    
    name_table_size = len(name_table)
    
    # Build header (0x12E bytes = 302)
    header = bytearray(302)
    struct.pack_into('<I', header, 0, MAGIC)
    struct.pack_into('<I', header, 4, 0)  # version?
    struct.pack_into('<I', header, 8, len(all_files))
    struct.pack_into('<I', header, 12, 0)  # unknown
    struct.pack_into('<I', header, 16, 0)  # unknown
    struct.pack_into('<I', header, 20, 0)  # unknown
    struct.pack_into('<I', header, 24, 0)  # unknown
    struct.pack_into('<I', header, 28, 0)  # unknown
    struct.pack_into('<I', header, 32, 0)  # unknown
    struct.pack_into('<I', header, 36, 0)  # unknown
    struct.pack_into('<I', header, 40, 0)  # unknown
    struct.pack_into('<I', header, 44, 0)  # unknown
    struct.pack_into('<I', header, 48, 0)  # unknown
    struct.pack_into('<I', header, 52, 0)  # unknown
    struct.pack_into('<I', header, 56, 0)  # unknown
    struct.pack_into('<I', header, 60, 0)  # unknown
    struct.pack_into('<I', header, 64, 0)  # unknown
    struct.pack_into('<I', header, 68, 0)  # unknown
    struct.pack_into('<I', header, 72, 0)  # unknown
    struct.pack_into('<I', header, 76, 0)  # unknown
    struct.pack_into('<I', header, 80, 0)  # unknown
    struct.pack_into('<I', header, 84, 0)  # unknown
    struct.pack_into('<I', header, 88, 0)  # unknown
    struct.pack_into('<I', header, 92, 0)  # unknown
    struct.pack_into('<I', header, 96, 0)  # unknown
    struct.pack_into('<I', header, 100, 0)  # unknown
    struct.pack_into('<I', header, 104, 0)  # unknown
    struct.pack_into('<I', header, 108, 0)  # unknown
    struct.pack_into('<I', header, 112, 0)  # unknown
    struct.pack_into('<I', header, 116, 0)  # unknown
    struct.pack_into('<I', header, 120, 0)  # unknown
    struct.pack_into('<I', header, 124, 0)  # unknown
    struct.pack_into('<I', header, 128, 0)  # unknown
    struct.pack_into('<I', header, 132, 0)  # unknown
    struct.pack_into('<I', header, 136, 0)  # unknown
    struct.pack_into('<I', header, 140, 0)  # unknown
    struct.pack_into('<I', header, 144, 0)  # unknown
    struct.pack_into('<I', header, 148, 0)  # unknown
    struct.pack_into('<I', header, 152, 0)  # unknown
    struct.pack_into('<I', header, 156, 0)  # unknown
    struct.pack_into('<I', header, 160, 0)  # unknown
    struct.pack_into('<I', header, 164, 0)  # unknown
    struct.pack_into('<I', header, 168, 0)  # unknown
    struct.pack_into('<I', header, 172, 0)  # unknown
    struct.pack_into('<I', header, 176, 0)  # unknown
    struct.pack_into('<I', header, 180, 0)  # unknown
    struct.pack_into('<I', header, 184, 0)  # unknown
    struct.pack_into('<I', header, 188, 0)  # unknown
    struct.pack_into('<I', header, 192, 0)  # unknown
    struct.pack_into('<I', header, 196, 0)  # unknown
    struct.pack_into('<I', header, 200, 0)  # unknown
    struct.pack_into('<I', header, 204, 0)  # unknown
    struct.pack_into('<I', header, 208, 0)  # unknown
    struct.pack_into('<I', header, 212, 0)  # unknown
    struct.pack_into('<I', header, 216, 0)  # unknown
    struct.pack_into('<I', header, 220, 0)  # unknown
    struct.pack_into('<I', header, 224, 0)  # unknown
    struct.pack_into('<I', header, 228, 0)  # unknown
    struct.pack_into('<I', header, 232, 0)  # unknown
    struct.pack_into('<I', header, 236, 0)  # unknown
    struct.pack_into('<I', header, 240, 0)  # unknown
    struct.pack_into('<I', header, 244, 0)  # unknown
    struct.pack_into('<I', header, 248, 0)  # unknown
    struct.pack_into('<I', header, 252, 0)  # unknown
    struct.pack_into('<I', header, 256, 0)  # unknown
    struct.pack_into('<I', header, 260, 0)  # unknown
    struct.pack_into('<I', header, 264, 0)  # unknown
    struct.pack_into('<I', header, 268, 0)  # unknown
    struct.pack_into('<I', header, 272, 0)  # unknown
    struct.pack_into('<I', header, 276, 0)  # unknown
    struct.pack_into('<I', header, 280, 0)  # unknown
    struct.pack_into('<I', header, 284, 0)  # unknown
    struct.pack_into('<I', header, 288, 0)  # unknown
    struct.pack_into('<I', header, 292, 0)  # unknown
    struct.pack_into('<I', header, 296, 0)  # unknown
    # 300 would be out of bounds (header is 302 bytes, max offset 298)
    
    # Build entry table and data section
    entry_table = bytearray()
    data_section = bytearray()
    data_pos = 0
    
    for i, (name, full_path) in enumerate(all_files):
        if name in modifications:
            content = modifications[name]
        else:
            with open(full_path, 'rb') as f:
                content = f.read()
        
        size = len(content)
        stored = size
        name_off = name_offsets[name]
        
        # Hash - compute simple hash like original
        h = 0
        for c in name.encode('latin-1'):
            h = (h * 31 + c) & 0xFFFFFFFF
        
        # Entry: hash, offset, stored, size, name_off, header
        entry_table.extend(struct.pack('<6I', h, data_pos, stored, size, name_off, 0))
        
        data_section.extend(content)
        data_pos += size
    
    # Combine: header + entry_table + name_table_size + name_table + data_section
    name_table_size_bytes = struct.pack('<I', name_table_size)
    archive = header + entry_table + name_table_size_bytes + name_table + data_section
    
    # Compress with zlib
    compressed = zlib.compress(archive, level=9)
    return compressed

# Modifications
modifications = {}

# 290-pred.bin - XP Levels - make all levels require 0 XP
new_290_content = b'<?xml version="1.0"?>\r\n<Levels>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n</Levels>\r\n'
new_290 = new_290_content + b'\x00' * (346 - len(new_290_content))
modifications['ai\\drivatarv2\\controllers\\290-pred.bin'] = new_290

# 187-pred.bin - PartDiscounts - use the correct XML from original archive
part_discounts = b'<?xml version="1.0"?>\r\n<PartDiscounts>\r\n\t<N DiscountPercent="1.0">\r\n\t\t<PartNames A="EngineTuning"/>\r\n\t\t<CarManufacturerCountries A="10"/>\r\n\t\t<PartLevels A="2" A="1"/>\r\n\t\t<PartManufacturers/>\r\n\t</N>\r\n</PartDiscounts>\r\n'
modifications['ai\\drivatarv2\\controllers\\187-pred.bin'] = part_discounts + b'\x00' * (346 - len(part_discounts))

# Also apply previous cheats
# carlist_e3.xml - Price=1
carlist_content = b'<?xml version="1.0"?>\r\n<CarList>\r\n\t<Car Name="Audi_R8_V10" Price="1" />\r\n\t<Car Name="BMW_M3_E92" Price="1" />\r\n\t<Car Name="Chevrolet_Corvette_ZR1" Price="1" />\r\n\t<Car Name="Dodge_Challenger_SRT8" Price="1" />\r\n\t<Car Name="Ford_Mustang_GT" Price="1" />\r\n\t<Car Name="Mazda_RX8" Price="1" />\r\n\t<Car Name="Mitsubishi_Lancer_Evo_X" Price="1" />\r\n\t<Car Name="Nissan_370Z" Price="1" />\r\n\t<Car Name="Porsche_911_GT3" Price="1" />\r\n\t<Car Name="Subaru_Impreza_WRX_STI" Price="1" />\r\n</CarList>\r\n'
modifications['careersettings\\carlist_e3.xml'] = carlist_content

# partdiscounts.xml - DiscountPercent=1.0 (career settings version)
partdiscounts_career = b'<?xml version="1.0"?>\r\n<PartDiscounts>\r\n\t<N DiscountPercent="1.0">\r\n\t\t<PartNames A="EngineTuning"/>\r\n\t\t<CarManufacturerCountries A="10"/>\r\n\t\t<PartLevels A="2" A="1"/>\r\n\t\t<PartManufacturers/>\r\n\t</N>\r\n</PartDiscounts>\r\n'
modifications['careersettings\\partdiscounts.xml'] = partdiscounts_career

# rarityregiondef.xml - CareerCarUnlock=0
rarity_content = b'<?xml version="1.0"?>\r\n<RarityRegionDef>\r\n\t<Region Name="Default">\r\n\t\t<Rarity Name="Common" CareerCarUnlock="0" />\r\n\t\t<Rarity Name="Uncommon" CareerCarUnlock="0" />\r\n\t\t<Rarity Name="Rare" CareerCarUnlock="0" />\r\n\t\t<Rarity Name="Legendary" CareerCarUnlock="0" />\r\n\t</Region>\r\n</RarityRegionDef>\r\n'
modifications['careersettings\\rarityregiondef.xml'] = rarity_content

print('Building archive from extracted files...')
compressed = build_archive_from_extracted('extracted/mega_ca2', modifications)
print(f'Compressed size: {len(compressed)}')

with open('game/media/cabs/Mega.ca2', 'wb') as f:
    f.write(compressed)
print('Written!')