#!/usr/bin/env python3
"""Create a cheat mod for Forza Motorsport (Xbox, 2005) Redline Recompiled.

Adds CareerCarGift="true" to every <Rewards> element in all three
rarity region definition XMLs inside Mega.ca2, so every career level
reward grants a free car gift.

Works at chunk level so the delta mod only contains the changed 4 MiB
chunk (chunk 0) — not the entire archive.
"""
import zlib
import struct
import re
import sys

CA2_PATH = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Mega.ca2"
MODDED_PATH = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Mega.ca2.modded"
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MiB
ALIGN = 2048


def unpack_ca2(path):
    raw = open(path, "rb").read()
    pos = 0
    chunks = []
    while pos < len(raw) and raw[pos : pos + 1] == b"\x78":
        z = zlib.decompressobj()
        u = z.decompress(raw[pos:])
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b"\0"))
        chunks.append((pos, raw[pos : pos + used], u))
        pos += used + pad
    return chunks


def find_rarity_blocks_with_sizes(data):
    """Find all zlib-compressed rarity XML blocks within `data`.
    Returns list of (offset, comp_len, uncomp_len, uncomp_bytes)."""
    blocks = []
    p = 0
    while True:
        p = data.find(b"\x78\xda", p)
        if p == -1:
            break
        try:
            z = zlib.decompressobj()
            u = z.decompress(data[p : p + 200000])
            if b"RarityRegionDef" in u or b"RarityRegionList" in u:
                co = zlib.decompressobj()
                _ = co.decompress(data[p : p + 200000])
                consumed = len(data[p : p + 200000]) - len(co.unused_data)
                blocks.append((p, consumed, len(u), u))
        except Exception:
            pass
        p += 1
    return blocks


def minify_xml(xml_str):
    """Remove whitespace between XML tags but keep attribute spacing."""
    # Remove whitespace after > and before <
    s = re.sub(r">\s+<", "><", xml_str)
    # Remove leading/trailing whitespace on lines
    s = re.sub(r"^\s+", "", s, flags=re.MULTILINE)
    s = re.sub(r"\s+$", "", s, flags=re.MULTILINE)
    # Collapse multiple newlines
    s = re.sub(r"\n+", "\n", s)
    return s


def add_career_gift_to_xml(xml_bytes, minify=False):
    """Add CareerCarGift="true" to every <Rewards> element."""
    xml_str = xml_bytes.decode("utf-8", errors="replace")

    if minify:
        xml_str = minify_xml(xml_str)

    def repl(m):
        attrs = m.group(1)
        close = m.group(2)
        if "CareerCarGift" in attrs:
            return m.group(0)
        attrs = attrs.strip()
        if close == "/":
            return f'<Rewards {attrs[:-1].strip()} CareerCarGift="true"/>'
        return f'<Rewards {attrs} CareerCarGift="true">'

    new_str = re.sub(r"<Rewards\s+([^>]*?)(/?)>", repl, xml_str)
    return new_str.encode("utf-8")


def compress_to_match(xml_bytes, target_comp_len):
    """Compress xml_bytes trying to hit target_comp_len exactly.
    Tries all levels + padding with XML comments. Returns (comp, len)."""
    best_comp = None
    best_len = None
    best_diff = None

    for level in range(1, 10):
        co = zlib.compressobj(level)
        comp = co.compress(xml_bytes) + co.flush()
        diff = abs(len(comp) - target_comp_len)
        if best_comp is None or diff < best_diff:
            best_comp = comp
            best_len = len(comp)
            best_diff = diff
        if len(comp) == target_comp_len:
            return comp, len(comp)

    # Padding with XML comments (wide search)
    tag = b"</RarityRegionList>" if b"</RarityRegionList>" in xml_bytes else b"</RarityRegionDef>"
    if tag in xml_bytes:
        for pad in range(1, 10000):
            comment = f"<!--{' ' * pad}-->".encode()
            padded = xml_bytes.replace(tag, comment + tag, 1)
            co = zlib.compressobj(9)
            comp = co.compress(padded) + co.flush()
            if len(comp) == target_comp_len:
                return comp, len(comp)
            diff = abs(len(comp) - target_comp_len)
            if diff < best_diff:
                best_comp = comp
                best_len = len(comp)
                best_diff = diff

    return best_comp, best_len


def main():
    chunks = unpack_ca2(CA2_PATH)
    print(f"Total chunks: {len(chunks)}")
    for i, (off, comp, uncomp) in enumerate(chunks):
        print(f"  Chunk {i}: uncomp_len={len(uncomp)} comp_len={len(comp)}")

    chunk0_data = bytearray(chunks[0][2])
    target_size = len(chunk0_data)

    rarity_blocks = find_rarity_blocks_with_sizes(bytes(chunk0_data))
    rarity_blocks.sort(key=lambda x: x[0], reverse=True)
    print(f"\nFound {len(rarity_blocks)} rarity blocks in chunk 0")

    total_diff = 0
    for offset, comp_len, uncomp_len, orig_xml in rarity_blocks:
        # Try without minification first
        new_xml = add_career_gift_to_xml(orig_xml, minify=False)
        new_comp, new_comp_len = compress_to_match(new_xml, comp_len)

        if new_comp_len != comp_len:
            # Try with minification
            new_xml_min = add_career_gift_to_xml(orig_xml, minify=True)
            new_comp_min, new_comp_min_len = compress_to_match(new_xml_min, comp_len)
            if new_comp_min_len == comp_len:
                new_xml = new_xml_min
                new_comp = new_comp_min
                new_comp_len = new_comp_min_len
                print(f"  Block 0x{offset:06X}: matched with minification")
            else:
                print(f"  Block 0x{offset:06X}: orig_comp={comp_len}B new_comp={new_comp_len}B "
                      f"(minified={new_comp_min_len}B) diff={new_comp_len - comp_len:+d}B")
        else:
            print(f"  Block 0x{offset:06X}: matched exactly")

        total_diff += new_comp_len - comp_len
        chunk0_data[offset : offset + comp_len] = new_comp

    print(f"\nTotal chunk 0 data size difference: {total_diff:+d} bytes")

    if len(chunk0_data) > target_size:
        print(f"ERROR: chunk 0 grew by {len(chunk0_data) - target_size} bytes — cannot fit in 4 MiB")
        sys.exit(1)
    elif len(chunk0_data) < target_size:
        pad_bytes = target_size - len(chunk0_data)
        chunk0_data.extend(b"\x00" * pad_bytes)
        print(f"Padded chunk 0 with {pad_bytes} zero bytes")

    co = zlib.compressobj(9)
    chunk0_comp = co.compress(bytes(chunk0_data)) + co.flush()
    pad0 = (-len(chunk0_comp)) % ALIGN

    with open(MODDED_PATH, "wb") as f:
        f.write(chunk0_comp)
        if pad0:
            f.write(b"\x00" * pad0)
        for i in range(1, len(chunks)):
            _, comp, _ = chunks[i]
            f.write(comp)
            pad = (-len(comp)) % ALIGN
            if pad:
                f.write(b"\x00" * pad)

    print(f"\nWritten modded CA2: {MODDED_PATH}")
    print(f"Chunk 0 comp: {len(chunk0_comp)}B (was {len(chunks[0][1])}B)")


if __name__ == "__main__":
    main()