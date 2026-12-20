import xml.etree.ElementTree as ET

# Modify carlist.xml - set all cars to Price=1, StartUnlocked=1, Rare=0
tree = ET.parse('extracted/cars/carlist.xml')
root = tree.getroot()

for car in root.findall('.//car'):
    car.set('Price', '1')
    car.set('StartUnlocked', '1')
    car.set('Rare', '0')

tree.write('extracted/cars/carlist.xml', encoding='utf-8', xml_declaration=True)
print('Modified carlist.xml')

# Modify carlist_e3.xml
tree = ET.parse('extracted/cars/carlist_e3.xml')
root = tree.getroot()

for car in root.findall('.//car'):
    car.set('Price', '1')
    car.set('StartUnlocked', '1')
    car.set('Rare', '0')

tree.write('extracted/cars/carlist_e3.xml', encoding='utf-8', xml_declaration=True)
print('Modified carlist_e3.xml')