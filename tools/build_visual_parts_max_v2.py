#!/usr/bin/env python3
"""Build visual_parts_max mod v2: give every car P0-P3 for FrontBumper, RearBumper, Wing, SideSkirt.

Fixes from v1:
1. Uses correct PART_SEQUENCES for each missing level (not copying P0)
2. Preserves existing P0-P3 for cars with complete sets
3. Assigns mfr=88 ("Forza Motorsport") for newly generated parts
4. Proper naming: "Forza Front Bumper 1", "Forza Front Bumper 2", etc.
5. Real downforce values: WindInstabilityScale 0.95/0.9/0.85, DragScale 0.99/0.98/0.97 for P1/P2/P3
6. File attribute: L0/L1/L2 progression for visual quality
"""

import sys
import os
import re
import zlib
import struct

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "tools"))
import eventmod

# Target categories and their configuration for generated parts
# NOTE: File progression (L0/L1/L2/L3 = performance tier) is PER-VEHICLE and PER-CATEGORY.
#       DO NOT hardcode file_p1/file_p2/file_p3 here - they are inferred per car from existing data.
#       Wrong File assignment corrupts savegames (loads wrong physics/parts).
CATEGORIES = {
    "FrontBumper": {
        "price_p1": 750, "price_p2": 1500, "price_p3": 1500,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.85",
        "drag_p1": "0.99", "drag_p2": "0.98", "drag_p3": "0.97",
        "name_prefix": "Forza Front Bumper",
    },
    "RearBumper": {
        "price_p1": 1000, "price_p2": 1000, "price_p3": 1000,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.85",
        "drag_p1": "0.99", "drag_p2": "0.98", "drag_p3": "0.97",
        "name_prefix": "Forza Rear Bumper",
    },
    "Wing": {
        "price_p1": 750, "price_p2": 1500, "price_p3": 1500,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.85",
        "drag_p1": "0.99", "drag_p2": "0.98", "drag_p3": "0.97",
        "name_prefix": "Forza Wing",
    },
    "SideSkirt": {
        "price_p1": 600, "price_p2": 600, "price_p3": 600,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.85",
        "drag_p1": "0.99", "drag_p2": "0.98", "drag_p3": "0.97",
        "name_prefix": "Forza Side Skirt",
    },
}

# Part name sequences for each level (P0, P1, P2, P3)
PART_SEQUENCES = {
    "FrontBumper": ["bumperFa_LOD", "bumperFb_LOD", "bumperFc_LOD", "bumperFd_LOD"],
    "RearBumper": [
        ("bumperRa_LOD", "exhausta_LOD"),
        ("bumperRb_LOD", "exhaustRb_LOD"),
        ("bumperRc_LOD", "exhaustRc_LOD"),
        ("bumperRd_LOD", "exhaustRd_LOD"),
    ],
    "Wing": ["winga_LOD", "wingb_LOD", "wingc_LOD", "wingd_LOD"],
    "SideSkirt": [
        ("skirtLa_LOD", "skirtRa_LOD"),
        ("skirtLb_LOD", "skirtRb_LOD"),
        ("skirtLc_LOD", "skirtRc_LOD"),
        ("skirtLd_LOD", "skirtRd_LOD"),
    ],
}

# Manufacturer ID for generated parts
MFR_FORZA = "88"


def extract_existing_levels(xml, category):
    """Extract existing P0-P3 entries from a category in the XML.
    Returns list of (level, element_xml) tuples for levels 0-3 that exist."""
    cat_pattern = rf'(<{category}>)(.*?)(</{category}>)'
    cat_match = re.search(cat_pattern, xml, re.DOTALL)
    if not cat_match:
        return []
    content = cat_match.group(2)

    pattern = rf'(<P([0-3])\b[^>]*>.*?</P\2>)'
    matches = list(re.finditer(pattern, content, re.DOTALL))
    result = []
    for m in matches:
        level = int(m.group(2))
        if level <= 3:
            result.append((level, m.group(1)))
    return result


def get_level_element(xml_or_content, category, level):
    """Get the XML element for a specific level in a category."""
    if f"<{category}>" in xml_or_content:
        cat_pattern = rf'(<{category}>)(.*?)(</{category}>)'
        cat_match = re.search(cat_pattern, xml_or_content, re.DOTALL)
        if not cat_match:
            return None
        content = cat_match.group(2)
    else:
        content = xml_or_content

    pattern = rf'(<P{level}\b[^>]*>.*?</P{level}>)'
    m = re.search(pattern, content, re.DOTALL)
    return m.group(1) if m else None


def get_parts_from_element(element_xml):
    """Extract the Parts element content from a P-level element."""
    parts_match = re.search(r'<Parts\b([^>]*)>(.*?)</Parts>', element_xml, re.DOTALL)
    if parts_match:
        parts_attrs = parts_match.group(1)
        parts_content = parts_match.group(2)
        return f' {parts_attrs}>{parts_content}</Parts>'
    parts_match = re.search(r'<Parts\b([^>]*)/>', element_xml)
    if parts_match:
        parts_attrs = parts_match.group(1)
        return f' {parts_attrs}/>'
    return ''


def get_name_from_element(element_xml):
    """Extract Name attribute from a P-level element."""
    name_match = re.search(r'Name="([^"]*)"', element_xml)
    return name_match.group(1) if name_match else ""


def get_mfr_from_element(element_xml):
    """Extract mfr attribute from a P-level element."""
    mfr_match = re.search(r'mfr="([^"]*)"', element_xml)
    return mfr_match.group(1) if mfr_match else "0"


def get_file_from_element(element_xml):
    """Extract File attribute from a P-level element."""
    file_match = re.search(r'File="([^"]*)"', element_xml)
    return file_match.group(1) if file_match else None


def analyze_file_progression(existing_levels, category):
    """Analyze the File progression pattern from existing levels.
    Returns a dict mapping level -> File value for levels 0-3.
    For levels not present, returns None (will be inferred)."""
    file_map = {}
    for level, level_xml in existing_levels.items():
        if level <= 3:
            file_val = get_file_from_element(level_xml)
            file_map[level] = file_val
    return file_map


def infer_file_for_level(file_map, level, category):
    """Infer the File value for a missing level based on existing progression.
    
    LOGIC (per user requirement):
    - Cars with NO parts (or only P0 stock) → use L2 for all generated levels (max visual tier)
    - Cars with parts but max tier < L2 → copy parts and upgrade to L2
    - Cars with L2 parts → preserve existing progression
    
    File tiers: L0=Stock, L1=Sport, L2=Adjustable/Max, L3=Race (unused)
    """
    # If we have the exact level, use it (preserve existing)
    if level in file_map and file_map[level] is not None:
        return file_map[level]
    
    # For FrontBumper and Wing, File attribute matters
    if category not in ("FrontBumper", "Wing"):
        return None  # RearBumper and SideSkirt don't use File
    
    # Determine the maximum File tier this car has for this category
    tier_order = {"L0": 0, "L1": 1, "L2": 2, "L3": 3}
    max_tier = -1
    for l, f in file_map.items():
        if f is not None:
            max_tier = max(max_tier, tier_order.get(f, 0))
    
    # If car has L2 or higher parts → preserve natural progression (don't downgrade)
    if max_tier >= 2:
        # Find nearest existing level to infer from
        lower_file = None
        for l in range(level - 1, -1, -1):
            if l in file_map and file_map[l] is not None:
                lower_file = file_map[l]
                break
        if lower_file is not None:
            return lower_file
        # Fallback: use L2 for generated levels
        return "L2"
    
    # Car has only L0/L1 parts (or no parts) → UPGRADE to L2 for visual max
    # This applies to generated levels (P1-P3 for cars missing them)
    return "L2"


def build_new_level_xml(category, level, template_xml, config, parts_for_level, file_map=None):
    """Build a new Pn element using the correct part model for this level."""
    # Extract parts from template to understand structure
    parts_str = get_parts_from_element(template_xml)
    
    # Build attributes for the new level
    attrs = []
    attrs.append(f'Name="{config["name_prefix"]} {level}"')
    
    price_key = f"price_p{level}"
    if price_key in config:
        attrs.append(f'Price="{config[price_key]}"')
    
    # File attribute: infer from car's existing progression
    if file_map is not None:
        file_val = infer_file_for_level(file_map, level, category)
        if file_val:
            attrs.append(f'File="{file_val}"')
    # RearBumper and SideSkirt: no File attribute (infer_file_for_level returns None)
    
    attrs.append('MassDiff="0"')
    
    if level == 0:
        # P0 uses default drag scale
        attrs.append('DragScale="1.0"')
        # P0 is stock part - use mfr="0"
        attrs.append('mfr="0"')
    else:
        # Downforce/aero values for generated levels
        wind_key = f"wind_p{level}"
        if wind_key in config:
            attrs.append(f'WindInstabilityScale="{config[wind_key]}"')
        
        drag_key = f"drag_p{level}"
        if drag_key in config:
            attrs.append(f'DragScale="{config[drag_key]}"')
        
        # P1-P3 are Forza Motorsport parts
        attrs.append(f'mfr="{MFR_FORZA}"')
    
    # Build the Parts element with the correct part models for this level
    if isinstance(parts_for_level, tuple):
        parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(parts_for_level))
    else:
        parts_attrs = f'P0="{parts_for_level}"'
    
    attr_str = " ".join(attrs)
    return f'\t\t<P{level} {attr_str}>\n\t\t\t<Parts {parts_attrs} />\n\t\t</P{level}>'


def ensure_category_has_p0_p3(xml, category):
    """Ensure a category has P0, P1, P2, P3. Returns modified XML.
    Preserves ALL existing levels - only adds missing P0-P3 for cars that don't have them."""
    config = CATEGORIES[category]
    parts_seq = PART_SEQUENCES[category]
    
    # Find the category block
    cat_pattern = rf'(<{category}>)(.*?)(</{category}>)'
    cat_match = re.search(cat_pattern, xml, re.DOTALL)
    if not cat_match:
        # Category doesn't exist at all - create it with P0-P3
        return create_full_category(xml, category)
    
    prefix = cat_match.group(1)
    content = cat_match.group(2)
    suffix = cat_match.group(3)
    
    # Check which levels exist (and have valid Parts elements) - check ALL levels
    existing_levels = {}
    for level in range(20):  # Check up to P19 to catch all existing levels
        pattern = rf'(<P{level}\b[^>]*>.*?</P{level}>)'
        m = re.search(pattern, content, re.DOTALL)
        if m:
            level_xml = m.group(1)
            # Verify this level has a Parts element with actual parts
            parts_match = re.search(r'<Parts\b[^>]*\sP\d+="[^"]+"', level_xml)
            if parts_match:
                existing_levels[level] = level_xml
            else:
                print(f"  {category}: P{level} exists but has no valid Parts, treating as missing")
    
    # If car already has P0-P3 (or more) with valid parts, PRESERVE everything as-is
    # Only add missing levels for cars that don't have complete P0-P3
    if set(existing_levels.keys()) >= {0, 1, 2, 3}:
        # Has at least P0-P3 - preserve all existing levels (including P4+)
        return xml
    
    # Car is missing some P0-P3 levels - we need to add the missing ones
    # But preserve ALL existing levels (including P4+)
    
    # Analyze File progression from existing levels
    file_map = analyze_file_progression(existing_levels, category)
    
    # Use the highest existing level (0-3) as template for structure
    template_level = max([l for l in existing_levels.keys() if l <= 3], default=-1)
    template_xml = existing_levels.get(template_level, "")
    
    # If no template at all (empty category), we'll create minimal ones
    if not template_xml:
        # Create a minimal template based on first part in sequence
        first_parts = parts_seq[0]
        if isinstance(first_parts, tuple):
            parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(first_parts))
        else:
            parts_attrs = f'P0="{first_parts}"'
        template_xml = f'<P0 Name="{category} 0" Price="0" MassDiff="0" DragScale="1.0" mfr="0">\n\t\t\t<Parts {parts_attrs}/>\n\t\t</P0>'
    
    # Build missing P0-P3 using correct part sequences
    new_content = ""
    for level in range(4):
        if level in existing_levels:
            # Preserve existing level
            if new_content:
                new_content += "\n"
            new_content += existing_levels[level]
        else:
            # Generate missing level with Forza parts
            parts_for_level = parts_seq[level]
            new_level_xml = build_new_level_xml(category, level, template_xml, config, parts_for_level, file_map)
            if new_content:
                new_content += "\n"
            new_content += new_level_xml
    
    # Append preserved higher levels (P4+)
    for level in sorted([l for l in existing_levels.keys() if l > 3]):
        new_content += "\n" + existing_levels[level]
    
    return xml[:cat_match.start(2)] + new_content + xml[cat_match.end(2):]


def create_full_category(xml, category):
    """Create a full P0-P3 category block for cars that don't have it at all."""
    config = CATEGORIES[category]
    parts_seq = PART_SEQUENCES[category]
    
    # Find where to insert (before </Upgrades>)
    upgrades_end = xml.rfind("</Upgrades>")
    if upgrades_end == -1:
        return xml
    
    # For cars with no category at all, use L2 for all generated levels (max visual tier).
    # WARNING: These are ONLY used when category is completely missing.
    # File progression (L=performance tier) MUST be inferred per-vehicle in normal cases.
    # Wrong File assignment corrupts savegames.
    default_files = {}
    if category in ("FrontBumper", "Wing"):
        # Cars with NO parts → use L2 for all levels (max visual quality)
        default_files = {0: "L2", 1: "L2", 2: "L2", 3: "L2"}
    else:
        # RearBumper/SideSkirt: no File attribute (performance tier not exposed via File)
        default_files = {0: None, 1: None, 2: None, 3: None}
    
    lines = []
    for level in range(4):
        parts = parts_seq[level]
        if isinstance(parts, tuple):
            parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(parts))
        else:
            parts_attrs = f'P0="{parts}"'
        
        attrs = []
        if level == 0:
            # P0 is the stock part - generic name, mfr=0
            attrs.append(f'Name="{category} 0"')
            price_key = f"price_p{level}"
            if price_key in config:
                attrs.append(f'Price="{config[price_key]}"')
            if default_files[level]:
                attrs.append(f'File="{default_files[level]}"')
            attrs.append('MassDiff="0"')
            attrs.append('DragScale="1.0"')
            attrs.append('mfr="0"')
        else:
            # P1-P3 are Forza Motorsport parts
            attrs.append(f'Name="{config["name_prefix"]} {level}"')
            price_key = f"price_p{level}"
            if price_key in config:
                attrs.append(f'Price="{config[price_key]}"')
            if default_files[level]:
                attrs.append(f'File="{default_files[level]}"')
            attrs.append('MassDiff="0"')
            wind_key = f"wind_p{level}"
            drag_key = f"drag_p{level}"
            if wind_key in config:
                attrs.append(f'WindInstabilityScale="{config[wind_key]}"')
            if drag_key in config:
                attrs.append(f'DragScale="{config[drag_key]}"')
            attrs.append(f'mfr="{MFR_FORZA}"')
        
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
    # Get the root directory (parent of tools/)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(script_dir)
    
    src_ca2 = os.path.join(root_dir, "game", "media", "cabs", "Cars.ca2")
    mod_dir = os.path.join(root_dir, "mods", "visual_parts_max", "media", "cabs")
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
    readme_path = os.path.join(root_dir, "mods", "visual_parts_max", "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(f"""# visual_parts_max

Gives every car in the game the full visual upgrade range P0–P3 for all four body part categories:

- FrontBumper
- RearBumper  
- Wing
- SideSkirt

## Rules

1. **P<nr> is a position index, not a stat level.** Modification levels are 0–3 (not P9/P11 — the higher P-indices in the base game are extra cosmetic variants, not "levels").

2. **Cars missing levels get proper progression entries** using the correct part model sequences:
   - FrontBumper: bumperFa_LOD → bumperFb_LOD → bumperFc_LOD → bumperFd_LOD
   - RearBumper: (bumperRa_LOD, exhausta_LOD) → (bumperRb_LOD, exhaustRb_LOD) → (bumperRc_LOD, exhaustRc_LOD) → (bumperRd_LOD, exhaustRd_LOD)
   - Wing: winga_LOD → wingb_LOD → wingc_LOD → wingd_LOD
   - SideSkirt: (skirtLa_LOD, skirtRa_LOD) → (skirtLb_LOD, skirtRb_LOD) → (skirtLc_LOD, skirtRc_LOD) → (skirtLd_LOD, skirtRd_LOD)

3. **Existing complete sets (P0-P3) are preserved** — cars like nissanskyline that already have full progressions are left untouched.

4. **Generated parts use mfr=88 ("Forza Motorsport")** with proper names: "Forza Front Bumper 1", "Forza Front Bumper 2", etc.

5. **Real downforce values** for generated levels:
   - P1: WindInstabilityScale=0.95, DragScale=0.99
   - P2: WindInstabilityScale=0.90, DragScale=0.98
   - P3: WindInstabilityScale=0.85, DragScale=0.97

6. **File attribute progression**: L0 → L1 → L1 for visual quality tiers.

## Installation

Place in `mods/visual_parts_max/` and enable via Main Menu → Recomp Settings → MODS.

## Build

```bash
python tools/build_visual_parts_max_v2.py
```

Modified {modified_count} of {len(car_tooldata)} car definitions.
""")
    
    print(f"Done! Mod written to {mod_dir}")
    print(f"README written to {readme_path}")


if __name__ == "__main__":
    main()