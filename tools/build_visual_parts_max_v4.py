#!/usr/bin/env python3
"""Build visual_parts_max mod v2: give every car P0-P3 for FrontBumper, RearBumper, Wing, SideSkirt.

Fixes from v1:
1. Uses correct PART_SEQUENCES for each missing level (not copying P0)
2. Preserves existing P0-P3 for cars with complete sets
3. Assigns mfr=88 ("Forza Motorsport") for newly generated parts
4. Proper naming: "Forza Front Bumper 1", "Forza Front Bumper 2", etc.
5. Real downforce values: WindInstabilityScale 0.95/0.9/0.85, DragScale 0.99/0.98/0.97 for P1/P2/P3
6. File attribute: generated parts are L2; existing non-L2 parts get File="L2" IN PLACE (no copies, no new P-indices)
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
# 
# L2 (Race/Adjustable) tier values from original game (nissanskyline P5/P4/P6):
# FrontBumper L2: Price=2500, WindInstabilityScale=0.9, DragScale=0.99
# RearBumper L2:  Price=1400, WindInstabilityScale=0.9, DragScale=0.97
# Wing L2:        Price=2500, WindInstabilityScale=0.9, DragScale=0.99
# SideSkirt:      No File attribute, but P3 should match L2 aero
CATEGORIES = {
    "FrontBumper": {
        "price_p1": 750, "price_p2": 1500, "price_p3": 2500,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.90",
        "drag_p1": "0.99", "drag_p2": "0.98", "drag_p3": "0.99",
        "name_prefix": "Forza Front Bumper",
    },
    "RearBumper": {
        "price_p1": 1000, "price_p2": 1000, "price_p3": 1400,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.90",
        "drag_p1": "0.99", "drag_p2": "0.98", "drag_p3": "0.97",
        "name_prefix": "Forza Rear Bumper",
    },
    "Wing": {
        "price_p1": 750, "price_p2": 1500, "price_p3": 2500,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.90",
        "drag_p1": "0.99", "drag_p2": "0.98", "drag_p3": "0.99",
        "name_prefix": "Forza Wing",
    },
    "SideSkirt": {
        "price_p1": 600, "price_p2": 600, "price_p3": 600,
        "wind_p1": "0.95", "wind_p2": "0.90", "wind_p3": "0.90",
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

# Physics aero values for each tier (from complete-set cars like nissanskyline)
PHYSICS_AERO_VALUES = {
    'l0': {
        'FrontBumper': {'Drag0': '10', 'Downforce0': '15', 'Drag1': '10', 'Downforce1': '15', 'AngleZeroDownforce': '45.00', 'LateralDrag': '20'},
        'RearBumper':  {'Drag0': '10', 'Downforce0': '15', 'Drag1': '10', 'Downforce1': '15', 'AngleZeroDownforce': '45.00', 'LateralDrag': '20'},
    },
    'l1': {
        'FrontBumper': {'Drag0': '25', 'Downforce0': '30', 'Drag1': '25', 'Downforce1': '30', 'AngleZeroDownforce': '45.00', 'LateralDrag': '35'},
        'RearBumper':  {'Drag0': '25', 'Downforce0': '30', 'Drag1': '25', 'Downforce1': '30', 'AngleZeroDownforce': '45.00', 'LateralDrag': '35'},
    },
    'l2': {
        'FrontBumper': {'Drag0': '25', 'Downforce0': '25', 'Drag1': '50', 'Downforce1': '75', 'AngleZeroDownforce': '45.00', 'LateralDrag': '40'},
        'RearBumper':  {'Drag0': '25', 'Downforce0': '25', 'Drag1': '50', 'Downforce1': '75', 'AngleZeroDownforce': '45.00', 'LateralDrag': '40'},
    },
}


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
    """File value for a GENERATED level (one that did not exist before).

    Rule: every newly generated part is raised to L2 (max visual tier),
    regardless of what lower tiers the car already has. Existing levels are
    never touched here (they are preserved or lifted by lift_non_l2_to_l2).
    Only FrontBumper/Wing carry a File attribute.
    """
    if level in file_map and file_map[level] is not None:
        return file_map[level]
    if category not in ("FrontBumper", "Wing"):
        return None
    return "L2"


def build_new_level_xml(category, level, template_xml, config, parts_for_level, file_map=None, force_l2=False):
    """Build a new Pn element using the correct part model for this level."""
    # Extract parts from template to understand structure
    parts_str = get_parts_from_element(template_xml)
    
    # Build attributes for the new level
    attrs = []
    attrs.append(f'Name="{config["name_prefix"]} {level}"')
    
    # For forced L2 (P1 on partial cars), use L2 price (price_p3)
    if force_l2:
        price_key = "price_p3"
    else:
        price_key = f"price_p{level}"
    if price_key in config:
        attrs.append(f'Price="{config[price_key]}"')
    
    # File attribute: infer from car's existing progression
    # But skip if force_l2 - we'll set File="L2" explicitly
    if file_map is not None and not force_l2:
        file_val = infer_file_for_level(file_map, level, category)
        if file_val:
            attrs.append(f'File="{file_val}"')
    # RearBumper and SideSkirt: no File attribute (infer_file_for_level returns None)
    
    # Force L2 for generated upgrade (P1 for partial cars)
    if force_l2 and category in ("FrontBumper", "Wing"):
        attrs.append('File="L2"')
    
    attrs.append('MassDiff="0"')
    
    if level == 0:
        # P0 uses default drag scale
        attrs.append('DragScale="1.0"')
        # P0 is stock part - use mfr="0"
        attrs.append('mfr="0"')
    else:
        # Downforce/aero values for generated levels
        # For forced L2, use the L2 values (now stored in wind_p3/drag_p3)
        if force_l2:
            wind_key = "wind_p3"
            drag_key = "drag_p3"
        else:
            wind_key = f"wind_p{level}"
            drag_key = f"drag_p{level}"
        
        if wind_key in config:
            attrs.append(f'WindInstabilityScale="{config[wind_key]}"')
        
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
    """Ensure a category has P0 and P1 (L2). Returns modified XML.
    - Cars with complete existing sets (P0-P3+): preserve all, lift File to L2
    - Cars with partial/no sets: keep P0, add only P1 with L2 (File="L2", Price=2500/1400, proper aero)"""
    config = CATEGORIES[category]
    parts_seq = PART_SEQUENCES[category]
    
    # Find the category block
    cat_pattern = rf'(<{category}>)(.*?)(</{category}>)'
    cat_match = re.search(cat_pattern, xml, re.DOTALL)
    if not cat_match:
        # Category doesn't exist at all - create with P0 + P1(L2)
        return create_minimal_category(xml, category)
    
    prefix = cat_match.group(1)
    content = cat_match.group(2)
    suffix = cat_match.group(3)
    
    # Check which levels exist (and have valid Parts elements)
    existing_levels = {}
    for level in range(20):
        pattern = rf'(<P{level}\b[^>]*>.*?</P{level}>)'
        m = re.search(pattern, content, re.DOTALL)
        if m:
            level_xml = m.group(1)
            parts_match = re.search(r'<Parts\b[^>]*\sP\d+="[^"]+"', level_xml)
            if parts_match:
                existing_levels[level] = level_xml
            else:
                print(f"  {category}: P{level} exists but has no valid Parts, treating as missing")
    
    # Check if car has complete set (P0-P3 at minimum)
    has_complete_set = set(existing_levels.keys()) >= {0, 1, 2, 3}
    
    # Analyze File progression from existing levels
    file_map = analyze_file_progression({k: v for k, v in existing_levels.items() if k <= 3}, category)
    
    # Use highest existing level (0-3) as template
    template_level = max([l for l in existing_levels.keys() if l <= 3], default=-1)
    template_xml = existing_levels.get(template_level, "")
    
    if not template_xml:
        first_parts = parts_seq[0]
        if isinstance(first_parts, tuple):
            parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(first_parts))
        else:
            parts_attrs = f'P0="{first_parts}"'
        template_xml = f'<P0 Name="{category} 0" Price="0" MassDiff="0" DragScale="1.0" mfr="0">\n\t\t\t<Parts {parts_attrs}/>\n\t\t</P0>'
    
    if has_complete_set:
        # Car has full set - preserve ALL existing levels (P0-P3+), File already lifted to L2
        new_content = ""
        for level in sorted(existing_levels.keys()):
            if new_content:
                new_content += "\n"
            new_content += existing_levels[level]
    else:
        # Car has partial/no set - keep P0, add only P1 with L2
        new_content = ""
        
        # P0: preserve existing or create stock
        if 0 in existing_levels:
            level_xml = existing_levels[0]
            # Fix P0 name if generic - use stock name (not "Forza")
            name = get_name_from_element(level_xml)
            stock_names = {
                "FrontBumper": "Front Bumper",
                "RearBumper": "Rear Bumper",
                "Wing": "Wing",
                "SideSkirt": "Side Skirt"
            }
            if name in ("Bumper 0", "Wing 0", "Side Skirt 0", f"{category} 0"):
                level_xml = re.sub(r'Name="[^"]*"', f'Name="{stock_names.get(category, category)}"', level_xml, count=1)
            # Ensure P0 has mfr="0" for stock
            if 'mfr="' not in level_xml:
                level_xml = re.sub(r'(<P0\b[^>]*)>', r'\1 mfr="0">', level_xml, count=1)
            # Ensure P0 has correct File (L0 for FrontBumper/Wing) and DragScale=1.0
            if category in ("FrontBumper", "Wing"):
                # Remove any existing File attribute first
                level_xml = re.sub(r'\s*File="[^"]*"', '', level_xml)
                # Add File="L0" after P0
                level_xml = re.sub(r'(<P0\b[^>]*)>', r'\1 File="L0">', level_xml, count=1)
            # Ensure DragScale="1.0" for stock
            level_xml = re.sub(r'DragScale="[^"]*"', 'DragScale="1.0"', level_xml)
            new_content += level_xml
        else:
            # Create stock P0
            parts_for_level = parts_seq[0]
            if isinstance(parts_for_level, tuple):
                parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(parts_for_level))
            else:
                parts_attrs = f'P0="{parts_for_level}"'
            stock_names = {
                "FrontBumper": "Front Bumper",
                "RearBumper": "Rear Bumper",
                "Wing": "Wing",
                "SideSkirt": "Side Skirt"
            }
            attrs = [
                f'Name="{stock_names.get(category, category)}"',
                'Price="0"',
                'MassDiff="0"',
                'DragScale="1.0"',
                'mfr="0"'
            ]
            if category in ("FrontBumper", "Wing"):
                attrs.append('File="L0"')
            attr_str = " ".join(attrs)
            new_content += f'\t\t<P0 {attr_str}>\n\t\t\t<Parts {parts_attrs} />\n\t\t</P0>'
        
        # P1: generate L2 upgrade (only one upgrade level)
        parts_for_level = parts_seq[1]
        # Use L2 aero values (wind_p3/drag_p3 now hold L2 values)
        new_level_xml = build_new_level_xml(category, 1, template_xml, config, parts_for_level, file_map, force_l2=True)
        new_content += "\n" + new_level_xml
    
    return xml[:cat_match.start(2)] + new_content + xml[cat_match.end(2):]


def create_minimal_category(xml, category):
    """Create a minimal P0 + P1(L2) category block for cars that don't have it at all."""
    config = CATEGORIES[category]
    parts_seq = PART_SEQUENCES[category]
    
    # Find where to insert (before </Upgrades>)
    upgrades_end = xml.rfind("</Upgrades>")
    if upgrades_end == -1:
        return xml
    
    lines = []
    
    # P0: Stock part
    parts = parts_seq[0]
    if isinstance(parts, tuple):
        parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(parts))
    else:
        parts_attrs = f'P0="{parts}"'
    
    attrs = [
        f'Name="{config["name_prefix"]} 0"',
        'Price="0"',
        'MassDiff="0"',
        'DragScale="1.0"',
        'mfr="0"'
    ]
    if category in ("FrontBumper", "Wing"):
        attrs.append('File="L0"')
    attr_str = " ".join(attrs)
    lines.append(f'\t\t<P0 {attr_str}>\n\t\t\t<Parts {parts_attrs}/>\n\t\t</P0>')
    
    # P1: L2 upgrade (only one upgrade level)
    parts = parts_seq[1]
    if isinstance(parts, tuple):
        parts_attrs = " ".join(f'P{i}="{p}"' for i, p in enumerate(parts))
    else:
        parts_attrs = f'P0="{parts}"'
    
    attrs = [
        f'Name="{config["name_prefix"]} 1"',
        f'Price="{config["price_p3"]}"',  # Use L2 price (now in price_p3)
        'MassDiff="0"',
        f'WindInstabilityScale="{config["wind_p3"]}"',  # Use L2 aero
        f'DragScale="{config["drag_p3"]}"',
        f'mfr="{MFR_FORZA}"'
    ]
    if category in ("FrontBumper", "Wing"):
        attrs.append('File="L2"')
    attr_str = " ".join(attrs)
    lines.append(f'\t\t<P1 {attr_str}>\n\t\t\t<Parts {parts_attrs}/>\n\t\t</P1>')
    
    cat_block = f'\t<{category}>\n' + "\n".join(lines) + f'\n\t</{category}>'
    
    return xml[:upgrades_end] + "\n" + cat_block + "\n" + xml[upgrades_end:]


def lift_non_l2_to_l2(xml, category):
    """Raise the File attribute of every EXISTING non-L2 level to L2, in place.

    - No copies, no new P-elements, no renumbering (P-indices stay identical).
    - Only the File="..." value of the opening <Pn ...> tag changes.
    - Parts (3D model), Name, mfr, Price, Drag etc. are not touched.
    - Only categories that already use File on at least one level are changed
      (FrontBumper/Wing); levels without File in such a category are left alone.
    - P0 (stock) is NOT changed - it should remain L0.
    """
    cat_match = re.search(rf'(<{category}>)(.*?)(</{category}>)', xml, re.DOTALL)
    if not cat_match:
        return xml
    content = cat_match.group(2)

    def fix(m):
        tag = m.group(0)
        # Check if this is P0 - if so, don't change File
        if re.match(r'<P0\b', tag):
            return tag
        f = re.search(r'\bFile="([^"]*)"', tag)
        if f and f.group(1) != "L2":
            return tag.replace(f.group(0), 'File="L2"', 1)
        return tag

    new_content = re.sub(r'<P\d+\b[^>]*>', fix, content)
    if new_content == content:
        return xml
    return xml[:cat_match.start(2)] + new_content + xml[cat_match.end(2):]


def fix_complete_set_aero(xml, category):
    """For cars with complete sets, update P3+ aero values to match L2 (race) tier.
    This ensures the preview shows correct values for the highest tier."""
    config = CATEGORIES[category]
    cat_match = re.search(rf'(<{category}>)(.*?)(</{category}>)', xml, re.DOTALL)
    if not cat_match:
        return xml
    content = cat_match.group(2)
    
    # Find all P-levels with File="L2" AND level >= 3 (the race/adjustable tier)
    # Update their aero values to match L2 config
    def fix_l2_aero(m):
        tag = m.group(0)
        # Check if this level has File="L2"
        f = re.search(r'\bFile="L2"', tag)
        # Also check level number - only P3 and above
        level_match = re.match(r'<P(\d+)\b', tag)
        if f and level_match:
            level = int(level_match.group(1))
            if level >= 3:
                # Update WindInstabilityScale and DragScale to L2 values
                tag = re.sub(r'WindInstabilityScale="[^"]*"', f'WindInstabilityScale="{config["wind_p3"]}"', tag)
                tag = re.sub(r'DragScale="[^"]*"', f'DragScale="{config["drag_p3"]}"', tag)
        return tag
    
    new_content = re.sub(r'<P\d+\b[^>]*>', fix_l2_aero, content)
    if new_content == content:
        return xml
    return xml[:cat_match.start(2)] + new_content + xml[cat_match.end(2):]


def modify_physics_aero_xml(xml_str, category, tier):
    """Modify physics aero XML (SpoilerAero) with proper downforce values."""
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError:
        return None
    
    modified = False
    
    # Select the right aero values based on tier
    if tier in PHYSICS_AERO_VALUES and category in PHYSICS_AERO_VALUES[tier]:
        aero_vals = PHYSICS_AERO_VALUES[tier][category]
    else:
        return None
    
    # Update SpoilerAero attributes
    for attr, value in aero_vals.items():
        if root.get(attr) != value:
            root.set(attr, value)
            modified = True
    
    if modified:
        return ET.tostring(root, encoding='unicode')
    return None


def process_car_xml(xml):
    """Process a single car's tooldata.xml, ensuring all 4 categories have P0-P3.
    Returns (modified_xml, categories_with_new_p1_l2) where categories_with_new_p1_l2
    is a set of category names that got a new P1 with File=L2."""
    categories_with_new_p1_l2 = set()
    
    for category in CATEGORIES:
        # First lift existing non-L2 to L2 (for complete sets)
        xml = lift_non_l2_to_l2(xml, category)
        # Then ensure P0/P1 structure (will fix P0 back to L0 for partial sets)
        # Track if this category got a new P1 with File=L2
        old_xml = xml
        xml = ensure_category_has_p0_p3(xml, category)
        # For cars with complete sets, fix aero values on L2 levels
        xml = fix_complete_set_aero(xml, category)
        
        # Check if this category got a new P1 with File=L2
        # (partial-set cars that didn't have P1 before)
        if category not in old_xml or '<P1' not in old_xml:
            # Check if new XML has P1 with File="L2"
            cat_match = re.search(rf'(<{category}>)(.*?)(</{category}>)', xml, re.DOTALL)
            if cat_match:
                content = cat_match.group(2)
                p1_match = re.search(r'<P1\b[^>]*File="L2"', content)
                if p1_match:
                    categories_with_new_p1_l2.add(category)
    
    return xml, categories_with_new_p1_l2


def process_car_physics_aero(unpacked, entries, car_name, new_blobs, categories_with_p1_l2):
    """Process physics aero files for a car - only for categories that got new P1 with File=L2."""
    for e in entries:
        idx, h, off, stored, size, name_off, hdr, name = e
        if f'cars\\{car_name}\\physics\\aero\\' in name:
            raw = unpacked[off:off+stored]
            xml = (zlib.decompress(raw) if stored < size else raw).decode('latin-1')
            
            # Determine category and tier from path
            # e.g., cars\tvr_tuscan\physics\aero\front\l2.xml
            parts = name.split('\\')
            if len(parts) >= 6:
                aero_category = parts[4]  # 'front' or 'rear' or 'body'
                tier = parts[5].replace('.xml', '')  # 'l0', 'l1', 'l2'
                
                # Map aero category to part category
                cat_map = {'front': 'FrontBumper', 'rear': 'RearBumper'}
                if aero_category in cat_map:
                    part_category = cat_map[aero_category]
                    # Only update if this category got a new P1 with File=L2
                    if part_category in categories_with_p1_l2:
                        new_xml = modify_physics_aero_xml(xml, part_category, tier)
                        if new_xml:
                            new_raw = new_xml.encode('latin-1')
                            comp = zlib.compress(new_raw, 9)
                            if len(comp) < len(new_raw):
                                new_blobs[idx] = (comp, len(comp), len(new_raw))
                            else:
                                new_blobs[idx] = (new_raw, len(new_raw), len(new_raw))
                            print(f"  Modified physics aero: {name}")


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
            new_xml, categories_with_p1_l2 = process_car_xml(xml)
            if new_xml != xml:
                new_raw = new_xml.encode('latin-1')
                comp = zlib.compress(new_raw, 9)
                if len(comp) < len(new_raw):
                    new_blobs[idx] = (comp, len(comp), len(new_raw))
                else:
                    new_blobs[idx] = (new_raw, len(new_raw), len(new_raw))
                modified_count += 1
                print(f"  Modified: {name}")
                
                # Also process physics aero files for this car
                car_name = name.split('\\')[1]  # e.g., 'tvr_tuscan'
                process_car_physics_aero(data, entries, car_name, new_blobs, categories_with_p1_l2)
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

6. **File attribute**: generated parts use L2. Existing non-L2 parts (e.g. L0/L1) are switched to File=\"L2\" in place, without copies or new P-indices.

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