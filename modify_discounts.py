import re

with open('extracted/careersettings/partdiscounts.xml', 'r') as f:
    content = f.read()

new_content = re.sub(r'DiscountPercent="[\d.]*\"', 'DiscountPercent="1.0"', content)

with open('extracted/careersettings/partdiscounts.xml', 'w') as f:
    f.write(new_content)

print('Modified partdiscounts.xml')
print('Replacements made:', len(re.findall(r'DiscountPercent="1.0"', new_content)))