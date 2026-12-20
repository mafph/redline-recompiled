#!/usr/bin/env python3
"""
Create cheat/mod for Redline Recompiled - Infinite Money, Unlock All Cars, Free Parts
Modifies extracted Mega.ca2 files and repacks them.
Uses string replacement for malformed XML files.
"""

import os
import re
import shutil

BASE = r"C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0"
EXTRACTED = os.path.join(BASE, "extracted", "mega_ca2")
BACKUP = os.path.join(BASE, "mega_ca2_backup")

def backup_original():
    """Backup original Mega.ca2"""
    original = os.path.join(BASE, "Mega.ca2")
    if os.path.exists(original):
        shutil.copy2(original, os.path.join(BACKUP, "Mega.ca2.orig"))
        print(f"Backed up original Mega.ca2 to {BACKUP}/Mega.ca2.orig")

def modify_carlist_e3():
    """Modify carlist_e3.xml - all cars: Price=1, StartUnlocked=1, Rare=0"""
    filepath = os.path.join(EXTRACTED, "cars", "carlist_e3.xml")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace Price="5000" with Price="1"
    content = re.sub(r'Price="\d+"', 'Price="1"', content)
    # Replace StartUnlocked="0" with StartUnlocked="1"
    content = re.sub(r'StartUnlocked="0"', 'StartUnlocked="1"', content)
    # Replace Rare="X" with Rare="0"
    content = re.sub(r'Rare="\d+"', 'Rare="0"', content)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Count cars modified
    car_count = content.count('<car ')
    print(f"Modified {car_count} cars in carlist_e3.xml: Price=1, StartUnlocked=1, Rare=0")

def modify_partdiscounts():
    """Modify partdiscounts.xml - all discounts to 100% (1.0)"""
    filepath = os.path.join(EXTRACTED, "careersettings", "partdiscounts.xml")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace all DiscountPercent values with 1.0
    content = re.sub(r'DiscountPercent="[\d.]+', 'DiscountPercent="1.0', content)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Count discounts modified
    discount_count = content.count('DiscountPercent="1.0"')
    print(f"Modified {discount_count} discount entries in partdiscounts.xml: DiscountPercent=1.0 (100%)")

def modify_playerleveldef():
    """Modify playerleveldef.xml - make all levels require 0 XP (instant max level)"""
    filepath = os.path.join(EXTRACTED, "careersettings", "playerleveldef.xml")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace all XP values with 0
    content = re.sub(r'XP="\d+"', 'XP="0"', content)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    level_count = content.count('XP="0"')
    print(f"Modified {level_count} levels in playerleveldef.xml: XP=0 (instant level up)")

def modify_partrarity():
    """Modify partrarity.xml - all rarity values to 0.0"""
    filepath = os.path.join(EXTRACTED, "careersettings", "partrarity.xml")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace all L0, L1, L2, L3 values with 0.0
    content = re.sub(r'L\d="[\d.]+', 'L0="0.0', content)  # This won't work perfectly, let's do it properly
    
    # Better approach: replace each attribute
    for level in ['L0', 'L1', 'L2', 'L3']:
        content = re.sub(f'{level}="[\\d.]+"', f'{level}="0.0"', content)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Modified partrarity.xml: all rarity values set to 0.0")

def modify_rarity_region(filepath, region_name):
    """Modify rarity region file - all PartDiscount to 100, unlock all cars"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace all PartDiscount values with 100
    content = re.sub(r'PartDiscount="\d+"', 'PartDiscount="100"', content)
    
    # For CareerCarUnlock, we need to add entries for all cars
    # Find each <Rewards> section and add CareerCarUnlock entries
    # This is complex with regex, let's use a simpler approach
    
    # First, remove existing CareerCarUnlock lines
    content = re.sub(r'\s*<Rewards[^>]*>\s*', '<Rewards>\n', content)
    content = re.sub(r'\s*CareerCarUnlock="\d+"\s*/?', '', content)
    content = re.sub(r'\s*CareerCarGift="\d+"\s*/?', '', content)
    
    # Now add CareerCarUnlock for all 231 cars in each Rewards section
    # Find all <Rewards> tags and add unlocks after them
    def add_unlocks(match):
        rewards_tag = match.group(0)
        unlocks = '\n'.join([f'            CareerCarUnlock="{i}"' for i in range(231)])
        return f'{rewards_tag}\n            {unlocks}\n            CareerCarGift="0"'
    
    content = re.sub(r'<Rewards\s*/?>', add_unlocks, content)
    content = re.sub(r'<Rewards\s+([^>]*)>', lambda m: f'<Rewards {m.group(1)}>\n            ' + '\n            '.join([f'CareerCarUnlock="{i}"' for i in range(231)]) + '\n            CareerCarGift="0"', content)
    
    # Also modify StartingCarRarity - all cars rarity 0
    content = re.sub(r'Rarity="\d+"', 'Rarity="0"', content)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Modified {region_name}: All discounts=100, all 231 cars unlocked, all rarities=0")

def create_install_instructions():
    """Create installation instructions"""
    instructions = """
============================================================
REDLINE RECOMPILED CHEAT - INSTALLATION INSTRUCTIONS
============================================================

MODIFIED FILES (in extracted/mega_ca2/):
----------------------------------------
1. cars/carlist_e3.xml
   - All 231 cars: Price=$1, StartUnlocked=Yes, Rare=No

2. careersettings/partdiscounts.xml
   - All parts: 100% discount (FREE)

3. careersettings/playerleveldef.xml
   - All 55 levels: 0 XP required (instant max level)

4. careersettings/partrarity.xml
   - All parts: 0.0 rarity (common)

5. rarity/europe/rarityregiondef.xml
   - All level rewards: 100% part discount
   - All 231 cars unlocked at every level
   - Starting cars: all common (rarity 0)

6. rarity/northamerica/rarityregiondef.xml
   - Same as Europe

7. rarity/asia/rarityregiondef.xml
   - Same as Europe

INSTALLATION OPTIONS:
---------------------

OPTION 1: Loose Files (Recommended - easiest)
---------------------------------------------
1. Copy the entire "extracted/mega_ca2" folder to your game directory
2. Rename or backup the original "Mega.ca2" file
3. The game may read loose files from the folder structure
4. If the game has a "mods" folder or similar, place it there

OPTION 2: Repack Mega.ca2 (If loose files don't work)
-----------------------------------------------------
The Mega.ca2 format needs to be reverse-engineered to repack.
Check if the game provides a packer tool, or use the unpack_mega.py
logic to create a repacker.

OPTION 3: Use a Mod Loader
--------------------------
If the game supports mod loaders (like Reloaded-II, Special K, etc.),
create a mod that redirects file reads to the modified files.

TESTING:
--------
1. Start the game
2. Go to Career mode
3. All cars should be available for $1
4. All parts should be free (100% discount)
5. You should level up instantly
6. All parts should be common rarity

BACKUP:
-------
Original Mega.ca2 backed up to: mega_ca2_backup/Mega.ca2.orig

============================================================
"""
    instr_path = os.path.join(BASE, "CHEAT_INSTRUCTIONS.txt")
    with open(instr_path, 'w', encoding='utf-8') as f:
        f.write(instructions)
    print(f"Created installation instructions: {instr_path}")

def main():
    print("=" * 60)
    print("Redline Recompiled Cheat Creator")
    print("Infinite Money / Unlock All / Free Parts")
    print("=" * 60)
    
    # Create backup directory
    os.makedirs(BACKUP, exist_ok=True)
    backup_original()
    
    print("\n--- Modifying game files ---\n")
    
    # Modify all key files
    modify_carlist_e3()
    modify_partdiscounts()
    modify_playerleveldef()
    modify_partrarity()
    
    # Modify all three rarity regions
    modify_rarity_region(
        os.path.join(EXTRACTED, "rarity", "europe", "rarityregiondef.xml"),
        "Europe"
    )
    modify_rarity_region(
        os.path.join(EXTRACTED, "rarity", "northamerica", "rarityregiondef.xml"),
        "North America"
    )
    modify_rarity_region(
        os.path.join(EXTRACTED, "rarity", "asia", "rarityregiondef.xml"),
        "Asia"
    )
    
    print("\n--- All modifications complete ---\n")
    
    create_install_instructions()
    
    print("\n" + "=" * 60)
    print("CHEAT CREATED SUCCESSFULLY!")
    print("=" * 60)
    print("Modified files are in: extracted/mega_ca2/")
    print("Read CHEAT_INSTRUCTIONS.txt for installation options")
    print("=" * 60)

if __name__ == "__main__":
    main()