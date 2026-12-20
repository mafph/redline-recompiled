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

data = unpack_ca2('game/media/cabs/Mega.ca2')
count = struct.unpack_from('<I', data, 8)[0]
names_at = 0x12E + 24 * count + 4
print('Count:', count)
print('Names at:', names_at)
name_table_size = struct.unpack_from('<I', data, names_at-4)[0]
print('Name table size:', name_table_size)
print('Data length:', len(data))

# Find where actual file data starts
for i in range(count):
    h, off, stored, size, name_off, hdr = struct.unpack_from('<6I', data, 0x12E + 24 * i)
    if off > 0:
        print('First data at entry', i, ': off=', off)
        break

data_start = names_at + name_table_size
print('Data section should start at:', data_start)
print('Data section start bytes:', data[data_start:data_start+20])

# Check if offsets are relative to data_start
for i in range(count):
    h, off, stored, size, name_off, hdr = struct.unpack_from('<6I', data, 0x12E + 24 * i)
    end = data.find(b'\0', names_at + name_off)
    name = data[names_at + name_off : end].decode('latin-1')
    if '290-pred.bin' in name or '187-pred.bin' in name:
        actual_off = data_start + off
        print(name, ': stored_off=', off, 'actual_off=', actual_off, 'stored=', stored, 'size=', size)
        if actual_off < len(data):
            content = data[actual_off:actual_off+size]
            print('  Content:', content[:100])
        else:
            print('  OFFSET OUT OF BOUNDS!')