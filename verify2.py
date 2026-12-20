import xml.etree.ElementTree as ET

# Verify carlist.xml modifications
tree = ET.parse('extracted/cars/carlist.xml')
root = tree.getroot()

cars = root.findall('.//car')
print(f'Total cars (lowercase): {len(cars)}')

cars2 = root.findall('.//Car')
print(f'Total cars (uppercase): {len(cars2)}')

# Check a few
for car in cars[:5]:
    name = car.get('name')
    price = car.get('Price')
    unlocked = car.get('StartUnlocked')
    rare = car.get('Rare')
    print(f'  {name}: Price={price}, StartUnlocked={unlocked}, Rare={rare}')

# Check all have Price=1, StartUnlocked=1, Rare=0
all_good = all(c.get('Price') == '1' and c.get('StartUnlocked') == '1' and c.get('Rare') == '0' for c in cars)
print(f'All cars modified correctly: {all_good}')