from pathlib import Path
#!/usr/bin/env python3
"""Verify the mod setup: sha1 in .bkg matches actual modded chunk 0 in Mega.ca2."""
import struct, zlib, hashlib

CA2 = str(Path(__file__).resolve().parents[1] / 'mods/CheatMod/media/cabs/Mega.ca2')
BKG = str(Path(__file__).resolve().parents[1] / 'mods/CheatMod/media/cabs/Mega.ca2.bkg')

# Read .bkg
bkg = open(BKG, "rb").read()
magic, cn, last_ulen = struct.unpack_from("<4s2I", bkg, 0)
print(f"BKG: magic={magic}, chunks={cn}, last_ulen={last_ulen}")
off, clen, sha1 = struct.unpack_from("<2I20s", bkg, 12)
print(f"  Chunk 0: offset=0x{off:06X}, comp_len={clen}, sha1={sha1.hex()}")

# Read chunk 0 from Mega.ca2
ca2 = open(CA2, "rb").read()
chunk0_comp = ca2[off:off+clen]
u = zlib.decompress(chunk0_comp)
actual_sha1 = hashlib.sha1(u).hexdigest()
print(f"\nActual chunk 0: decompressed={len(u)} bytes, sha1={actual_sha1}")
print(f"SHA-1 match: {actual_sha1 == sha1.hex()}")

# Check CareerCarGift
count = u.count(b'CareerCarGift="true"')
print(f'CareerCarGift="true" count: {count}')
print(f"Magic: 0x{struct.unpack_from('<I', u, 0)[0]:08X}")