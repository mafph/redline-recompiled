import zlib, struct

MAGIC = 0xC0C0AAAA
CHUNK_SIZE = 4 * 1024 * 1024
ALIGN = 2048

def unpack_ca2(path):
    raw = open(path, "rb").read()
    pos = 0
    out = []
    while pos < len(raw) and raw[pos : pos + 1] == b"\x78":
        z = zlib.decompressobj()
        out.append(z.decompress(raw[pos:]))
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b"\0"))
        pos += used + pad
    data = b"".join(out)
    if struct.unpack_from("<I", data, 0)[0] != MAGIC:
        print(f"Unexpected archive magic: {struct.unpack_from('<I', data, 0)[0]:08X}")
        return None
    return data

def parse_archive(data):
    count = struct.unpack_from("<I", data, 8)[0]
    names_at = 0x12E + 24 * count + 4
    entries = []
    for i in range(count):
        h, off, stored, size, name_off, hdr = struct.unpack_from("<6I", data, 0x12E + 24 * i)
        end = data.find(b"\0", names_at + name_off)
        name = data[names_at + name_off : end].decode("latin-1")
        entries.append([i, h, off, stored, size, name_off, hdr, name])
    return count, entries

data = unpack_ca2('game/media/cabs/Mega.ca2')
if data:
    count, entries = parse_archive(data)
    
    # Extract key files
    key_files = [
        'cars/carlist_e3.xml',
        'careersettings/partdiscounts.xml',
        'careersettings/playerleveldef.xml',
        'rarity/europe/rarityregiondef.xml',
        'rarity/northamerica/rarityregiondef.xml',
        'rarity/asia/rarityregiondef.xml',
    ]
    
    for e in entries:
        if e[7] in key_files:
            raw = data[e[2] : e[2] + e[3]]
            content = zlib.decompress(raw) if e[3] < e[4] else raw
            out_path = f"extracted/{e[7]}"
            import os
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, 'wb') as f:
                f.write(content)
            print(f"Extracted: {e[7]} ({len(content)} bytes)")