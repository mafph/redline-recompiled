import zlib

with open('mods/cheat_unlock_all/media/cabs/Mega.ca2', 'rb') as f:
    data = f.read()

decompressed = zlib.decompress(data)
print('Decompressed size:', len(decompressed))

count = decompressed.count(b'Price="1"')
print(f'Price="1" occurrences: {count}')

count2 = decompressed.count(b'CareerCarUnlock="0"')
print(f'CareerCarUnlock="0" occurrences: {count2}')

count3 = decompressed.count(b'DiscountPercent="1.0"')
print(f'DiscountPercent="1.0" occurrences: {count3}')

count4 = decompressed.count(b'XP="0"')
print(f'XP="0" occurrences: {count4}')

# Also check original game Mega.ca2
with open('game/media/cabs/Mega.ca2', 'rb') as f:
    data2 = f.read()
decompressed2 = zlib.decompress(data2)
print()
print('Original game Mega.ca2 decompressed size:', len(decompressed2))
count = decompressed2.count(b'Price="1"')
print(f'Price="1" occurrences: {count}')
count2 = decompressed2.count(b'CareerCarUnlock="0"')
print(f'CareerCarUnlock="0" occurrences: {count2}')