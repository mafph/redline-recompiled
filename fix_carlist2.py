import xml.etree.ElementTree as ET

# Modify carlist.xml - set all cars to Price=1
tree = ET.parse('extracted/cars/peugot206/physics/carlist.xml')
root = tree.getroot()

for car in root.findall('.//car'):
    car.set('Price', '1')

tree.write('extracted/cars/peugot206/physics/carlist.xml', encoding='utf-8', xml_declaration=True)
print('Modified cars/peugot206/physics/carlist.xml')