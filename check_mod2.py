import zlib
with open('mods/cheat_unlock_all/media/cabs/Mega.ca2', 'rb') as f:
    data = f.read()
decomp = zlib.decompress(data)
print(f'Mod Mega.ca2 decompressed size: {len(decomp)}')
for term in [b'Discount="100"', b'Rarity="Common"', b'Credits="9999999"', b'Unlock="True"', b'Locked="False"', b'Price="0"']:
    count = decomp.count(term)
    print(f'  {term.decode()}: {count} occurrences')