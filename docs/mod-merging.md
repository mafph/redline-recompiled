# Automatic CA2 mod merging

At startup, Redline looks for enabled mods that replace the same CA2 archive.
It compares each archive member with the original disc archive, then builds a
new CA2 and matching BKG index in the executable's modcache directory.
The original disc and mod files remain unchanged.

The launcher's **Mods** page lets you enable mods and move them up or down.
The saved order is used on the next game start. New mods are appended in
alphabetical order. Later mods win when they change the same member or
replace the same loose file. The game also reads this order when launched
directly using the same `build/recomp.ini`.

Use **Scan conflicts** in the launcher after changing the order or enabled
mods. The report lists conflicting members and loose files with the winning
mod. The full report is written to `build/modconflicts.txt`. The scan examines
generated mod data. Python build scripts are not executed. The scanner covers
CA2 members and loose files under `media/`.

Changes to different archive
members are preserved. When two mods change the same member, the later mod wins
for that entire member. XML changes within one member are not combined.

Full CA2 replacements and BKG1 chunk deltas are supported. Deltas may
contain compressed or uncompressed chunks and must have matching chunk hashes. Archives must
retain the original member names and order. Unsupported or invalid overlapping
archives are logged and the original disc archive is used for that launch.

Single delta mods are also converted into a complete cached archive. Legacy BDF1 files require
conversion using tools/make_patch.py. The cache is generated automatically
when overlapping archives are found.
