import sys
sys.path.insert(0, r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools')
import eventmod
import zlib

src_ca2 = r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2'
data = eventmod.unpack_ca2(src_ca2)
count, entries = eventmod.parse_archive(data)

car_folders = set()
for e in entries:
    idx, h, off, stored, size, name_off, hdr, name = e
    if name.startswith('cars/') and '/tooldata.xml' in name:
        folder = name.split('/')[1]
        car_folders.add(folder)

with open(r'C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\car_list.txt', 'w') as f:
    for folder in sorted(car_folders):
        f.write(folder + '\n')
print('Done, found', len(car_folders), 'cars')