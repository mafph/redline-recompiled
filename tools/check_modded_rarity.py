#!/usr/bin/env python3
import zlib, re

CA2 = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Mega.ca2.modded"
raw = open(CA2, "rb").read()

# Decompress chunk 0
z = zlib.decompressobj()
u = z.decompress(raw[0:])
chunk0 = u[:4194304]

# Find rarity blocks
p = 0
count = 0
while True:
    p = chunk0.find(b"\x78\xda", p)
    if p == -1:
        break
    try:
        zo = zlib.decompressobj()
        content = zo.decompress(chunk0[p:p + 200000])
        if b"RarityRegionDef" in content or b"RarityRegionList" in content:
            count += 1
            ccg = re.findall(rb'CareerCarGift="[^"]*"', content)
            rewards_ccg = re.findall(rb'<Rewards[^>]*CareerCarGift[^>]*>', content)
            print(f"Block 0x{p:06X}: CareerCarGift count={len(ccg)}, Rewards-with-CCG tags={len(rewards_ccg)}")
            for c in ccg[:5]:
                print(f"  {c.decode('utf-8', errors='replace')}")
            # Show a sample Rewards tag
            rw = re.findall(rb'<Rewards[^>]*>', content)
            if rw:
                print(f"  Sample Rewards: {rw[0].decode('utf-8', errors='replace')[:200]}")
            print()
    except Exception as e:
        pass
    p += 1

print(f"Total rarity blocks: {count}")
