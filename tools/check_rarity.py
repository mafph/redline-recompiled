#!/usr/bin/env python3
import zlib, re

CA2 = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Mega.ca2"
raw = open(CA2, "rb").read()

# Decompress chunk 0
z = zlib.decompressobj()
u = z.decompress(raw[0:])
chunk0 = u[:4194304]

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
            print(f"=== Block at 0x{p:06X} ===")
            print(content[:1500].decode("utf-8", errors="replace"))
            print("...")
            rewards = re.findall(rb"<Rewards[^>]*>", content)
            print(f"<Rewards> tags: {len(rewards)}")
            for r in rewards[:5]:
                print(f"  {r.decode('utf-8', errors='replace')}")
            # Check if CareerCarGift already present
            ccg = re.findall(rb'CareerCarGift="[^"]*"', content)
            print(f'CareerCarGift occurrences: {len(ccg)}')
            for c in ccg[:5]:
                print(f"  {c.decode('utf-8', errors='replace')}")
            print()
    except Exception as e:
        print(f"Error at 0x{p:06X}: {e}")
    p += 1

print(f"Total rarity blocks: {count}")
