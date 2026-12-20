import struct
import zlib
import os

MAGIC = 0xC0C0AAAA

def read_archive(path):
    with open(path, 'rb') as f:
        data = f.read()
    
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
        content = zlib.decompress(raw) if stored < size else raw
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
    
    # Write header
    with open(output_path, 'wb') as out:
        # Magic + unknown + count
        out.write(struct.pack('<III', MAGIC, 0, len(files)))
        # 0x12E - 12 = 290 bytes of padding/unknown
        out.write(b'\0' * 290)
        # File entries
        for e in file_entries:
            out.write(struct.pack('<6I', e['h'], e['off'], e['stored'], e['size'], e['name_off'], e['hdr']))
        # Count again
        out.write(struct.pack('<I', len(files)))
        # Names table
        out.write(names_data)
        # File data
        out.write(file_data)
    
    print(f'Wrote {output_path} ({os.path.getsize(output_path)} bytes)')

# Read original mega.cab
print('Reading original mega.cab...')
files = read_archive('build/heap-soak/20261216-223022/hdd/Partition4/mega.cab')

# Replace modified files
modified = {
    'cars/carlist.xml': 'extracted/cars/carlist.xml',
    'cars/carlist_e3.xml': 'extracted/cars/carlist_e3.xml',
    'careersettings/partdiscounts.xml': 'extracted/careersettings/partdiscounts.xml',
}

for name, path in modified.items():
    with open(path, 'rb') as f:
        content = f.read()
    for f in files:
        if f['name'] == name:
            f['content'] = content
            print(f'Replaced: {name} ({len(content)} bytes)')
            break

# Write new mega.cab
print('Writing new mega.cab...')
write_archive(files, 'game/media/cabs/Mega.ca2.new')