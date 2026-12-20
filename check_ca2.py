import zlib, struct
raw = open('game/media/cabs/Cars.ca2', 'rb').read()
print('Size:', len(raw))
print('First 32 bytes:', raw[:32].hex())
print('Starts with 0x78:', raw[0:1] == b'\x78')