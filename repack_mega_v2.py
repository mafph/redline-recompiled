import zlib, struct

MAGIC = 0xC0C0AAAA

def unpack_ca2(path):
    raw = open(path, 'rb').read()
    pos = 0
    out = []
    while pos < len(raw) and raw[pos:pos+1] == b'\x78':
        z = zlib.decompressobj()
        out.append(z.decompress(raw[pos:]))
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b'\0'))
        pos += used + pad
    data = b''.join(out)
    if struct.unpack_from('<I', data, 0)[0] != MAGIC:
        print('Unexpected archive magic')
        return None
    return data

def parse_archive(data):
    count = struct.unpack_from('<I', data, 8)[0]
    names_at = 0x12E + 24 * count + 4
    entries = []
    for i in range(count):
        h, off, stored, size, name_off, hdr = struct.unpack_from('<6I', data, 0x12E + 24 * i)
        end = data.find(b'\0', names_at + name_off)
        name = data[names_at + name_off : end].decode('latin-1')
        entries.append([i, h, off, stored, size, name_off, hdr, name])
    name_table_size = struct.unpack_from('<I', data, names_at-4)[0]
    data_start = names_at + name_table_size
    return count, entries, names_at, name_table_size, data_start

def repack_ca2(data, entries, names_at, name_table_size, data_start, modifications):
    # Build new data section
    new_data = bytearray()
    new_entries = []
    name_table = bytearray()
    name_offsets = {}
    
    # First pass: collect all names and build name table
    for e in entries:
        name = e[7]
        if name not in name_offsets:
            name_offsets[name] = len(name_table)
            name_table.extend(name.encode('latin-1'))
            name_table.append(0)
    
    # Second pass: build new data and entries
    data_pos = 0
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, name = e
        if name in modifications:
            content = modifications[name]
            new_stored = len(content)
            new_size = len(content)
        else:
            # Read from original data section
            actual_off = data_start + off
            content = data[actual_off:actual_off+size]
            new_stored = stored
            new_size = size
        
        new_off = data_pos
        new_data.extend(content)
        data_pos += len(content)
        
        new_name_off = name_offsets[name]
        new_entries.append([idx, h, new_off, new_stored, new_size, new_name_off, hdr, name])
    
    # Build new archive
    # Header: 0x12E bytes
    header = bytearray(data[:0x12E])
    struct.pack_into('<I', header, 8, len(new_entries))
    
    # Entry table: 24 bytes each
    entry_table = bytearray()
    for e in new_entries:
        entry_table.extend(struct.pack('<6I', e[1], e[2], e[3], e[4], e[5], e[6]))
    
    # Name table size (4 bytes) + name table
    name_table_size_bytes = struct.pack('<I', len(name_table))
    
    # Combine: header + entry_table + name_table_size + name_table + DATA SECTION
    new_archive = header + entry_table + name_table_size_bytes + name_table + new_data
    
    # Compress with zlib
    compressed = zlib.compress(new_archive, level=9)
    return compressed

# Read ORIGINAL Mega.ca2 (not the one I just wrote)
# First, let's check if there's a backup or we need to re-extract
import os
original_path = 'game/media/cabs/Mega.ca2'
# The extracted folder has the original files, let's use those to rebuild

# Actually, let's read the current Mega.ca2 and see what's in it
data = unpack_ca2(original_path)
count, entries, names_at, name_table_size, data_start = parse_archive(data)

print('Current archive:')
print(f'  Count: {count}')
print(f'  Names at: {names_at}')
print(f'  Name table size: {name_table_size}')
print(f'  Data start: {data_start}')
print(f'  Data length: {len(data)}')
print(f'  Data section length: {len(data) - data_start}')

# Check if data section exists
if data_start >= len(data):
    print('ERROR: No data section in current archive!')
    print('Need to rebuild from extracted files...')
else:
    print('Data section exists')

# Read the correct content from extracted files
modifications = {}

# 290-pred.bin - XP Levels - make all levels require 0 XP
with open('extracted/mega_ca2/ai/drivatarv2/controllers/290-pred.bin', 'rb') as f:
    orig_290 = f.read()
print(f'Original 290-pred.bin: {orig_290[:100]}')

new_290_content = b'<?xml version="1.0"?>\r\n<Levels>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n</Levels>\r\n'
new_290 = new_290_content + b'\x00' * (346 - len(new_290_content))
modifications['ai\\drivatarv2\\controllers\\290-pred.bin'] = new_290

# 187-pred.bin - PartDiscounts - read from extracted
with open('extracted/mega_ca2/ai/drivatarv2/controllers/187-pred.bin', 'rb') as f:
    orig_187 = f.read()
print(f'Original 187-pred.bin: {orig_187[:100]}')

# The extracted 187-pred.bin has MLPData, not PartDiscounts!
# We need the PartDiscounts XML from the ORIGINAL archive
# Let's check if we can find it in the current archive data section
for e in entries:
    name = e[7]
    if '187-pred.bin' in name:
        actual_off = data_start + e[2]
        if actual_off < len(data):
            content = data[actual_off:actual_off+e[4]]
            print(f'Found 187-pred.bin in archive: {content[:200]}')
            modifications['ai\\drivatarv2\\controllers\\187-pred.bin'] = content
        else:
            print('187-pred.bin not in data section')
            # Use a default PartDiscounts with 1.0
            part_discounts = b'<?xml version="1.0"?>\r\n<PartDiscounts>\r\n\t<N DiscountPercent="1.0">\r\n\t\t<PartNames A="EngineTuning"/>\r\n\t\t<CarManufacturerCountries A="10"/>\r\n\t\t<PartLevels A="2" A="1"/>\r\n\t\t<PartManufacturers/>\r\n\t</N>\r\n</PartDiscounts>\r\n'
            modifications['ai\\drivatarv2\\controllers\\187-pred.bin'] = part_discounts + b'\x00' * (346 - len(part_discounts))

# Also check 290-pred.bin in current archive
for e in entries:
    name = e[7]
    if name == 'ai\\drivatarv2\\controllers\\290-pred.bin':
        actual_off = data_start + e[2]
        if actual_off < len(data):
            content = data[actual_off:actual_off+e[4]]
            print(f'Found 290-pred.bin in archive: {content[:200]}')

print('Modifications prepared')
for k, v in modifications.items():
    print(f'  {k}: {len(v)} bytes')

# Repack
new_compressed = repack_ca2(data, entries, names_at, name_table_size, data_start, modifications)
print(f'New compressed size: {len(new_compressed)}')

# Write
with open('game/media/cabs/Mega.ca2', 'wb') as f:
    f.write(new_compressed)
print('Written!')