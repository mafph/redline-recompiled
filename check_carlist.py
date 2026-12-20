import zlib, struct, re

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

data = unpack_ca2('game/media/cabs/Mega.ca2')
count, entries, names_at, name_table_size, data_start = parse_archive(data)

# Check carlist.xml
for e in entries:
    name = e[7]
    if name == 'cars\\carlist.xml':
        actual_off = data_start + e[2]
        if actual_off < len(data):
            content = data[actual_off:actual_off+e[4]]
            print(f'{name}:')
            print(content[:500])
            print()
            prices = re.findall(rb'Price="(\d+)"', content)
            print(f'Prices found: {prices[:20]}')
            print(f'Total Price entries: {len(prices)}')
            if prices:
                unique = set(prices)
                print(f'Unique prices: {unique}')