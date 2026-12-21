#!/usr/bin/env python3
"""Build cheat mod: inject CareerCarGift into rarity XMLs inside Mega.ca2."""
import sys, struct, zlib, hashlib, os

CA2_MAGIC = 0xC0C0AAAA
CHUNK_SIZE = 4 * 1024 * 1024
ALIGN = 2048

def unpack_ca2(path):
    raw = open(path, "rb").read()
    pos = 0
    chunks = []
    while pos < len(raw) and raw[pos:pos+1] == b"\x78":
        z = zlib.decompressobj()
        u = z.decompress(raw[pos:])
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b"\0"))
        chunks.append((pos, raw[pos:pos+used], u))
        pos += used + pad
    data = b"".join(u for _, _, u in chunks)
    if struct.unpack_from("<I", data, 0)[0] != CA2_MAGIC:
        sys.exit(f"{path}: unexpected archive magic")
    return chunks, data

def pack_ca2(archive_bytes, out_path):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    chunks = []
    pos = 0
    with open(out_path, "wb") as f:
        for off in range(0, len(archive_bytes), CHUNK_SIZE):
            chunk = archive_bytes[off:off+CHUNK_SIZE]
            co = zlib.compressobj(9)
            z = co.compress(chunk) + co.flush()
            pad = (-len(z)) % ALIGN
            chunks.append((pos, len(z), hashlib.sha1(chunk).digest()))
            f.write(z)
            if pad:
                f.write(b"\0" * pad)
            pos += len(z) + pad
    nchunks = len(chunks)
    last_ulen = len(archive_bytes) - (nchunks - 1) * CHUNK_SIZE if nchunks else 0
    with open(out_path + ".bkg", "wb") as bf:
        bf.write(struct.pack("<4s2I", b"BKG1", nchunks, last_ulen))
        for off, clen, sha1 in chunks:
            bf.write(struct.pack("<2I20s", off, clen, sha1))
    return chunks

def main():
    if len(sys.argv) < 3:
        print("Usage: build_cheat.py <vanilla.ca2> <out.ca2>")
        sys.exit(1)
    vanilla_path = sys.argv[1]
    out_path = sys.argv[2]

    chunks, data = unpack_ca2(vanilla_path)

    # Parse entry table
    nentries = struct.unpack_from("<I", data, 4)[0]
    entry_offset = 0x12E  # After header + entry count + magic
    print(f"Entries: {nentries}")

    # Find rarity files
    targets = {
        b"cars/rarity/asia.xml": None,
        b"cars/rarity/europe.xml": None,
        b"cars/rarity/northamerica.xml": None,
    }

    for i in range(nentries):
        off = entry_offset + i * 44
        fname_off, fdata_off, fdata_len, fcomp_len = struct.unpack_from("<IIII", data, off)
        fname = data[fname_off:fname_off+64].split(b"\x00")[0]
        for target in targets:
            if fname == target:
                targets[target] = (fname_off, fdata_off, fdata_len, fcomp_len, i)
                break

    # Modify each rarity file
    for target, val in targets.items():
        if val is None:
            print(f"WARNING: {target.decode()} not found!")
            continue
        fname_off, fdata_off, fdata_len, fcomp_len, idx = val

        # Decompress file data
        z = zlib.decompressobj()
        xml_data = z.decompress(data[fdata_off:fdata_off+fcomp_len])
        xml_str = xml_data.decode('utf-8')

        # Count Car entries and add CareerCarGift
        car_count = xml_str.count('<Car ')
        gift_count = xml_str.count('CareerCarGift')
        print(f"{target.decode()}: {car_count} cars, existing CareerCarGift: {gift_count}")

        # Insert CareerCarGift="true" into each <Car entry
        new_xml = xml_str.replace('<Car ', '<Car CareerCarGift="true" ')
        new_xml_data = new_xml.encode('utf-8')

        # Update data in place (may change size)
        data = data[:fdata_off] + new_xml_data + data[fdata_off+fcomp_len:]
        shift = len(new_xml_data) - fcomp_len
        print(f"  Shift: {shift:+d} bytes")

        # Update entry table
        struct.pack_into("<I", data, off + 8, len(new_xml_data))  # fdata_len
        struct.pack_into("<I", data, off + 12, len(new_xml_data))  # fcomp_len

    # Pack
    pack_ca2(data, out_path)
    print(f"Written: {out_path}")
    print(f"CareerCarGift count in output: {data.count(b'CareerCarGift')}")

if __name__ == "__main__":
    main()
