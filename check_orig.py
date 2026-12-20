import zlib
with open('game/media/cabs/Mega.ca2', 'rb') as f:
    data = f.read()
decomp = zlib.decompress(data)
print(f'Original Mega.ca2 decompressed size: {len(decomp)}')
for term in [b'Price="1"', b'Discount="100"', b'Rarity="Common"', b'Credits="9999999"', b'Level="0"']:
    count = decomp.count(term)
    print(f'  {term.decode()}: {count} occurrences')