#!/usr/bin/env python3
"""Build visual_parts_max mod: give every car P0-P3 for FrontBumper, RearBumper, Wing, SideSkirt.

Mod structure:
  mods/visual_parts_max/media/cabs/Cars.ca2  (modified archive)
  mods/visual_parts_max/media/cabs/Cars.ca2.bkg  (backup manifest)
  mods/visual_parts_max/README.md

Uses eventmod's unpack_ca2, parse_archive, pack_ca2, make_bkg_bytes.
"""

import sys
import os
import re
import zlib
import struct
import hashlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "tools"))
import eventmod

# Target categories and their base part name patterns
CATEGORIES = {
    "FrontBumper": {
        "base_parts": ["bumperFa_LOD"],
        "price_p1": 750, "price_p2": 1500, "price_p3": 1500,
        "file_p1": "L0", "file_p2": "L1", "file_p3": "L1",
        "wind_p1": "0.99", "wind_p2": "0.95", "wind_p3": "0.9",
        "drag_p1": "0.999", "drag_p2": "0.995", "drag_p3": "0.99",
    },
    "RearBumper": {
        "base_parts": ["bumperRa_LOD", "exhausta_LOD"],
        "price_p1": 1000, "price_p2": 1000, "price_p3": 1000,
        "file_p1": None, "file_p2": None, "file_p3": None,
        "wind_p1": "0.95", "wind_p2": "0.95", "wind_p3": "0.9",
        "drag_p1": "0.995", "drag_p2": "0.995", "drag_p3": "0.99",
    },
    "Wing": {
        "base_parts": ["winga_LOD"],
        "price_p1": 750, "price_p2": 1500, "price_p3": 1500,
        "file_p1": "L0", "file_p2": "L1", "file_p3": "L1",
        "wind_p1": "0.99", "wind_p2": "0.95", "wind_p3": "0.9",
        "drag_p1": "0.999", "drag_p2": "0.995", "drag_p3": "0.99",
    },
    "SideSkirt": {
        "base_parts": ["skirtLa_LOD", "skirtRa_LOD"],
        "price_p1": 600, "price_p2": 600, "price_p3": 600,
        "file_p1": None, "file_p2": None, "file_p3": None,
        "wind_p1": "0.99", "wind_p2": "0.99", "wind_p3": "0.9",
        "drag_p1": "0.99", "drag_p2": "0.99", "drag_p3": "0.99",
    },
}

# Part name sequences for generated placeholders (when copying up)
PART_SEQUENCES = {
    "FrontBumper": ["bumperFa_LOD", "bumperFb_LOD", "bumperFc_LOD", "bumperFd_LOD"],
    "RearBumper": [("bumperRa_LOD", "exhausta_LOD"), ("bumperRb_LOD", "exhaustRb_LOD"), ("bumperRc_LOD", "exhaustRc_LOD"), ("bumperRd_LOD", "exhaustRd_LOD")],
    "Wing": ["winga_LOD", "wingb_LOD", "wingc_LOD", "wingd_LOD"],
    "SideSkirt": [("skirtLa_LOD", "skirtRa_LOD"), ("skirtLb_LOD", "skirtRb_LOD"), ("skirtLc_LOD", "skirtRc_LOD"), ("skirtLd_LOD", "skirtRd_LOD")],
}

def extract_existing_levels(xml, category):
    """Extract existing P0-P3 entries from a category in the XML.
    Returns list of (level, element_xml) tuples for levels 0-3 that exist."""
    # First find the category block
    cat_pattern = rf'(<{category}>)(.*?)(</{category}>)'
    cat_match = re.search(cat_pattern, xml, re.DOTALL)
    if not cat_match:
        return []
    content = cat_match.group(2)
    
    # Search within the category content only
    pattern = rf'(<P([0-3])\b[^>]*>.*?</P\2>)'
    matches = list(re.finditer(pattern, content, re.DOTALL))
    result = []
    for m in matches:
        level = int(m.group(2))
        if level <= 3:
            result.append((level, m.group(1)))
    return result

def get_highest_existing_level(xml, category):
    """Get the highest existing level (0-3) for a category, or -1 if none."""
    levels = extract_existing_levels(xml, category)
    if not levels:
        return -1
    return max(l for l, _ in levels)

def get_level_element(xml_or_content, category, level):
    """Get the XML element for a specific level in a category.
    Can accept either full XML or just the category content."""
    # Check if this looks like full XML (contains the category tag)
    if f"<{category}>" in xml_or_content:
        # Full XML - find category block first
        cat_pattern = rf'(<{category}>)(.*?)(</{category}>)'
        cat_match = re.search(cat_pattern, xml_or_content, re.DOTALL)
        if not cat_match:
            return None
        content = cat_match.group(2)
    else:
        # Already just the category content
        content = xml_or_content
    
    pattern = rf'(<P{level}\b[^>]*>.*?</P{level}>)'
    m = re.search(pattern, content, re.DOTALL)
    return m.group(1) if m else None

def build_new_level_xml(category, level, template_xml, config):
    """Build a new Pn element by copying from template and adjusting attributes."""
    # Extract parts from template (handles both <Parts>...</Parts> and <Parts .../>)
    parts_match = re.search(r'<Parts\b([^>]*)>(.*?)</Parts>', template_xml, re.DOTALL)
    if parts_match:
        parts_attrs = parts_match.group(1)
        parts_content = parts_match.group(2)
        parts_str = f' {parts_attrs}>{parts_content}</Parts>'
    else:
        # Self-closing <Parts .../>
        parts_match = re.search(r'<Parts\b([^>]*)/>', template_xml)
        if parts_match:
            parts_attrs = parts_match.group(1)
            parts_str = f' {parts_attrs}/>'
        else:
            parts_str = ''
    
    # Extract name from template
    name_match = re.search(r'Name="([^"]*)"', template_xml)
    base_name = name_match.group(1) if name_match else f"{category} {level}"
    
    # Build attributes
    attrs = []
    attrs.append(f'Name="{base_name} {level}"')
    
    price_key = f"price_p{level}"
    if price_key in config:
        attrs.append(f'Price="{config[price_key]}"')
    elif level == 0:
        # P0 price from template or default
        price_match = re.search(r'Price="([^"]*)"', template_xml)
        attrs.append(f'Price="{price_match.group(1) if price_match else "0"}"')
    
    file_key = f"file_p{level}"
    if file_key in config and config[file_key]:
        attrs.append(f'File="{config[file_key]}"')
    elif level == 0:
        # P0 file from template
        file_match = re.search(r'File="([^"]*)"', template_xml)
        if file_match:
            attrs.append(f'File="{file_match.group(1)}"')
    
    attrs.append(f'MassDiff="0"')
    
    if level == 0:
        # P0 uses default drag scale
        attrs.append('DragScale="1.0"')
    else:
        wind_key = f"wind_p{level}"
        if wind_key in config:
            attrs.append(f'WindInstabilityScale="{config[wind_key]}"')
        
        drag_key = f"drag_p{level}"
        if drag_key in config:
            attrs.append(f'DragScale="{config[drag_key]}"')
    
    attrs.append('mfr="0"')
    
    attr_str = " ".join(attrs)
    return f'\t\t<P{level} {attr_str}>\n\t\t\t<Parts{parts_str}\n\t\t</P{level}>'

def ensure_category_has_p0_p3(xml, category):
    """Ensure a category has P0, P1, P2, P3. Returns modified XML."""
    config = CATEGORIES[category]
    
    # Find the category block
    cat_pattern = rf'(<{category}>)(.*?)(</{category}>)'
    cat_match = re.search(cat_pattern, xml, re.DOTALL)
    if not cat_match:
        # Category doesn't exist at all - create it with P0-P3
        return create_full_category(xml, category)
    
    prefix = cat_match.group(1)
    content = cat_match.group(2)
    suffix = cat_match.group(3)
    
    # Check which levels exist
    existing_levels = set()
    for level in range(4):
        pattern = rf'(<P{level}\b[^>]*>.*?</P{level}>)'
        if re.search(pattern, content, re.DOTALL):
            existing_levels.add(level)
    
    if existing_levels == {0, 1, 2, 3}:
        return xml  # Already has P0-P3
    
    # Get template (highest existing level, or P0 if only P0 exists)
    highest = max(existing_levels) if existing_levels else -1
    template_level = highest if highest >= 0 else 0
    template_xml = get_level_element(content, category, template_level)
    
    if not template_xml and highest >= 0:
        # Fallback to P0
        template_xml = get_level_element(content, category, 0)
    
    # If still no template (e.g., empty category), create a minimal one
    if not template_xml:
        # Create a minimal template based on PART_SEQUENCES
        parts_seq = PART_SEQUENCES[category]
        parts = parts_seq[0]
        if isinstance(parts, tuple):
            parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(parts))
        else:
            parts_attrs = f'P0="{parts}"'
        template_xml = f'<P0 Name="{category} 0" Price="0" MassDiff="0" DragScale="1.0">\n\t\t\t<Parts {parts_attrs}/>\n\t\t</P0>'
    
    # Build missing levels
    new_content = content
    for level in range(4):
        if level in existing_levels:
            continue
        new_level_xml = build_new_level_xml(category, level, template_xml, config)
        new_content += "\n" + new_level_xml
    
    return xml[:cat_match.start(2)] + new_content + xml[cat_match.end(2):]

def create_full_category(xml, category):
    """Create a full P0-P3 category block for cars that don't have it at all."""
    config = CATEGORIES[category]
    parts_seq = PART_SEQUENCES[category]
    
    # Find where to insert (after the last category or before </Upgrades>)
    # Insert before </Upgrades>
    upgrades_end = xml.rfind("</Upgrades>")
    if upgrades_end == -1:
        return xml
    
    lines = []
    for level in range(4):
        parts = parts_seq[level]
        if isinstance(parts, tuple):
            parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(parts))
        else:
            parts_attrs = f'P0="{parts}"'
        
        attrs = []
        attrs.append(f'Name="{category} {level}"')
        price_key = f"price_p{level}"
        if price_key in config:
            attrs.append(f'Price="{config[price_key]}"')
        file_key = f"file_p{level}"
        if config[file_key]:
            attrs.append(f'File="{config[file_key]}"')
        attrs.append('MassDiff="0"')
        if level == 0:
            attrs.append('DragScale="1.0"')
        else:
            wind_key = f"wind_p{level}"
            drag_key = f"drag_p{level}"
            if wind_key in config:
                attrs.append(f'WindInstabilityScale="{config[wind_key]}"')
            if drag_key in config:
                attrs.append(f'DragScale="{config[drag_key]}"')
        attrs.append('mfr="0"')
        
        attr_str = " ".join(attrs)
        lines.append(f'\t\t<P{level} {attr_str}>\n\t\t\t<Parts {parts_attrs}/>\n\t\t</P{level}>')
    
    cat_block = f'\t<{category}>\n' + "\n".join(lines) + f'\n\t</{category}>'
    
    return xml[:upgrades_end] + "\n" + cat_block + "\n" + xml[upgrades_end:]

def process_car_xml(xml):
    """Process a single car's tooldata.xml, ensuring all 4 categories have P0-P3."""
    for category in CATEGORIES:
        xml = ensure_category_has_p0_p3(xml, category)
    return xml

def main():
    src_ca2 = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2"
    mod_dir = r"C:\Users\Marco\mods\visual_parts_max\media\cabs"
    out_ca2 = os.path.join(mod_dir, "Cars.ca2")
    
    print(f"Reading {src_ca2}...")
    data = eventmod.unpack_ca2(src_ca2)
    count, entries = eventmod.parse_archive(data)
    print(f"Total entries: {count}")
    
    # Find car tooldata.xml entries
    car_tooldata = [e for e in entries if e[7].startswith('cars\\') and e[7].endswith('tooldata.xml')]
    print(f"Car tooldata.xml entries: {len(car_tooldata)}")
    
    # Process each car's XML
    modified_count = 0
    new_blobs = {}
    
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, name = e
        raw = data[off:off+stored]
        
        if name.startswith('cars\\') and name.endswith('tooldata.xml'):
            xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            new_xml = process_car_xml(xml)
            if new_xml != xml:
                new_raw = new_xml.encode('latin-1')
                comp = zlib.compress(new_raw, 9)
                if len(comp) < len(new_raw):
                    new_blobs[idx] = (comp, len(comp), len(new_raw))
                else:
                    new_blobs[idx] = (new_raw, len(new_raw), len(new_raw))
                modified_count += 1
                print(f"  Modified: {name}")
            else:
                new_blobs[idx] = (raw, stored, size)
        else:
            new_blobs[idx] = (raw, stored, size)
    
    print(f"Modified {modified_count} car tooldata.xml files")
    
    # Rebuild archive
    by_offset = sorted(entries, key=lambda e: e[2])
    first_off = by_offset[0][2]
    prefix = bytearray(data[:first_off])
    
    body = bytearray()
    cur_off = first_off
    total_size = 0
    for e in by_offset:
        idx = e[0]
        blob, nstored, nsize = new_blobs[idx]
        e[2] = cur_off
        e[3] = nstored
        e[4] = nsize
        body.extend(blob)
        cur_off += len(blob)
        total_size += nsize
    
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, _ = e
        struct.pack_into("<6I", prefix, 0x12E + 24 * idx, h, off, stored, size, name_off, hdr)
    
    struct.pack_into("<I", prefix, 16, first_off + len(body))
    struct.pack_into("<I", prefix, 20, first_off + total_size)
    
    archive_bytes = bytes(prefix) + bytes(body)
    
    print(f"Writing {out_ca2}...")
    eventmod.pack_ca2(archive_bytes, out_ca2)
    
    # Write README
    readme_path = os.path.join(os.path.dirname(mod_dir), "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(f"""# visual_parts_max

Gives every car in the game the full visual upgrade range P0–P3 for all four body part categories:

- FrontBumper
- RearBumper  
- Wing
- SideSkirt

## Rules

1. **P<nr> is a position index, not a stat level.** Modification levels are 0–3 (not P9/P11 — the higher P-indices in the base game are extra cosmetic variants, not "levels").

2. **Cars missing levels get placeholder entries** (generated incrementing part names, e.g. `bumperFb_LOD`, `bumperFc_LOD`, …).

3. **Existing lower-level mods are copied up:** if a car has e.g. only P0–P2, the mod adds a P3 that is a **copy of the highest existing level — visually identical — but with better performance stats** (race-level: `WindInstabilityScale="0.9"`, `DragScale="0.99"`).

4. Cars that already have P0–P3 for a category are left untouched.

## Installation

Place in `mods/visual_parts_max/` and enable via Main Menu → Recomp Settings → MODS.

## Build

```bash
python tools/build_visual_parts_max.py
```

Modified {modified_count} of {len(car_tooldata)} car definitions.
""")
    
    print(f"Done! Mod written to {mod_dir}")
    print(f"README written to {readme_path}")

if __name__ == "__main__":
    main()