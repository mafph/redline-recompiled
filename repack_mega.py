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
    return count, entries, names_at

def repack_ca2(data, entries, names_at, modifications):
    new_data = bytearray()
    new_entries = []
    name_table = bytearray()
    name_offsets = {}
    
    for e in entries:
        name = e[7]
        if name not in name_offsets:
            name_offsets[name] = len(name_table)
            name_table.extend(name.encode('latin-1'))
            name_table.append(0)
    
    data_pos = 0
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, name = e
        if name in modifications:
            content = modifications[name]
            new_stored = len(content)
            new_size = len(content)
        else:
            content = data[off:off+size]
            new_stored = stored
            new_size = size
        
        new_off = data_pos
        new_data.extend(content)
        data_pos += len(content)
        
        new_name_off = name_offsets[name]
        new_entries.append([idx, h, new_off, new_stored, new_size, new_name_off, hdr, name])
    
    header = bytearray(data[:0x12E])
    struct.pack_into('<I', header, 8, len(new_entries))
    
    entry_table = bytearray()
    for e in new_entries:
        entry_table.extend(struct.pack('<6I', e[1], e[2], e[3], e[4], e[5], e[6]))
    
    name_table_size = struct.pack('<I', len(name_table))
    
    new_archive = header + entry_table + name_table_size + name_table
    
    compressed = zlib.compress(new_archive, level=9)
    return compressed

data = unpack_ca2('game/media/cabs/Mega.ca2')
count, entries, names_at = parse_archive(data)

modifications = {}

# 290-pred.bin - XP Levels - make all levels require 0 XP
new_290_content = b'<?xml version="1.0"?>\r\n<Levels>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n\t<L XP="0"/>\r\n</Levels>\r\n'
new_290 = new_290_content + b'\x00' * (346 - len(new_290_content))
modifications['ai\\drivatarv2\\controllers\\290-pred.bin'] = new_290

# 187-pred.bin - PartDiscounts - keep original (already has 1.0)
orig_187 = data[24907776:24907776+346]
modifications['ai\\drivatarv2\\controllers\\187-pred.bin'] = orig_187

print('Modifications prepared')
print(f'290-pred.bin new size: {len(new_290)}')
print(f'187-pred.bin size: {len(orig_187)}')

new_compressed = repack_ca2(data, entries, names_at, modifications)
print(f'New compressed size: {len(new_compressed)}')

with open('game/media/cabs/Mega.ca2', 'wb') as f:
    f.write(new_compressed)
print('Written!')