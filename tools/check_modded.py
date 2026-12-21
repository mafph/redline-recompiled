#!/usr/bin/env python3
import zlib, os

modded = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Mega.ca2.modded"
raw = open(modded, "rb").read()
print(f"Modded file size: {len(raw)}")

z = zlib.decompressobj()
u = z.decompress(raw[0:])
chunk0 = u[:4194304]

count_true = chunk0.count(b'CareerCarGift="true"')
count_any = chunk0.count(b'CareerCarGift=')
print(f'CareerCarGift="true" count in modded chunk 0: {count_true}')
print(f'CareerCarGift= count (any value): {count_any}')

modsp = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\CheatMod\media\cabs\Mega.ca2"
print(f"Mods dir Mega.ca2 exists: {os.path.exists(modsp)}")
if os.path.exists(modsp):
    print(f"Mods dir Mega.ca2 size: {os.path.getsize(modsp)}")
    same = open(modsp, "rb").read() == open(modded, "rb").read()
    print(f"Identical to game modded: {same}")
