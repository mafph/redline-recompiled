import struct
import zlib
import os

MAGIC = 0xC0C0AAAA

def read_archive(path):
    with open(path, 'rb') as f:
        compressed = f.read()
    
    data = zlib.decompress(compressed)
    
    magic = struct.unpack_from('<I', data, 0)[0]
    if magic != MAGIC:
        raise ValueError('Not a valid archive')
    
    count = struct.unpack_from('<I', data, 8)[0]
    names_at = 0x12E + 24 * count + 4
    
    files = []
    for i in range(count):
        h, off, stored, size, name_off, hdr = struct.unpack_from('<6I', data, 0x12E + 24 * i)
        end = data.find(b'\0', names_at + name_off)
        name = data[names_at + name_off : end].decode('latin-1')
        raw = data[off : off + stored]
        # Files in Cars.ca2 are already decompressed in the outer stream
        # stored == size means uncompressed, stored < size means compressed
        if stored < size:
            content = zlib.decompress(raw)
        else:
            content = raw
        files.append({
            'name': name,
            'content': content,
            'stored': stored,
            'size': size,
            'h': h,
            'hdr': hdr
        })
    
    return files

def write_archive(files, output_path):
    # Build names table
    names_data = b''
    name_offsets = []
    for f in files:
        name_offsets.append(len(names_data))
        names_data += f['name'].encode('latin-1') + b'\0'
    
    names_at = 0x12E + 24 * len(files) + 4
    
    # Build file data
    file_data = b''
    file_entries = []
    for i, f in enumerate(files):
        content = f['content']
        compressed = zlib.compress(content, level=9)
        if len(compressed) < len(content):
            stored = len(compressed)
            data = compressed
        else:
            stored = len(content)
            data = content
        
        off = len(file_data)
        file_data += data
        file_entries.append({
            'h': f['h'],
            'off': off,
            'stored': stored,
            'size': len(content),
            'name_off': name_offsets[i],
            'hdr': f['hdr']
        })
    
    # Write header + file entries + names + file data
    header_and_entries = bytearray()
    header_and_entries += struct.pack('<III', MAGIC, 0, len(files))
    header_and_entries += b'\0' * 290
    for e in file_entries:
        header_and_entries += struct.pack('<6I', e['h'], e['off'], e['stored'], e['size'], e['name_off'], e['hdr'])
    header_and_entries += struct.pack('<I', len(files))
    header_and_entries += names_data
    
    # Compress the whole thing
    full_data = bytes(header_and_entries) + file_data
    compressed = zlib.compress(full_data, level=9)
    
    with open(output_path, 'wb') as out:
        out.write(compressed)
    
    print(f'Wrote {output_path} ({os.path.getsize(output_path)} bytes)')

# Read original Cars.ca2
print('Reading original Cars.ca2...')
files = read_archive('game/media/cabs/Cars.ca2')

# Replace modified file
modified_path = 'extracted/cars/peugot206/physics/carlist.xml'
with open(modified_path, 'rb') as f:
    content = f.read()

for f in files:
    if f['name'] == 'cars\\peugot206\\physics\\carlist.xml':
        f['content'] = content
        print(f'Replaced: {f["name"]} ({len(content)} bytes)')
        break

# Write new Cars.ca2
print('Writing new Cars.ca2...')
write_archive(files, 'game/media/cabs/Cars.ca2.new')