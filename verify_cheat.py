import zlib, struct

MAGIC = 0xC0C0AAAA
CHUNK_SIZE = 4 * 1024 * 1024
ALIGN = 2048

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
        print(f'Unexpected archive magic: {struct.unpack_from("<I", data, 0)[0]:08X}')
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

data = unpack_ca2('game/media/cabs/Mega.ca2')
count, entries, names_at = parse_archive(data)

# Check our modified files
for e in entries:
    name = e[7]
    if name in ['cars/carlist_e3.xml', 'careersettings/partdiscounts.xml', 'careersettings/playerleveldef.xml', 'careersettings/partrarity.xml', 'rarity/europe/rarityregiondef.xml', 'rarity/northamerica/rarityregiondef.xml', 'rarity/asia/rarityregiondef.xml']:
        content = data[e[2]:e[2]+e[4]]
        print(f'{name}: {len(content)} bytes')
        # Check for our modifications
        if b'Price="1"' in content:
            print('  -> Price=1 found')
        if b'DiscountPercent="1.0"' in content:
            print('  -> DiscountPercent=1.0 found')
        if b'XP="0"' in content:
            print('  -> XP=0 found')
        if b'PartDiscount="100"' in content:
            print('  -> PartDiscount=100 found')
        if b'CareerCarUnlock="0"' in content:
            print('  -> CareerCarUnlock=0 found')