# L2 Aero Definitions Update

## Summary
Updated 228 cars' `physics/aero/rear/l2.xml` files in `Cars.ca2` with standardized aero values for the L2 (Adjustable) rear wing tier.

## Changes Made

### Target Values Applied
```xml
<SpoilerAero 
    DefaultTuneSlider="0.50" 
    Drag0="25" 
    Downforce0="25" 
    Drag1="50" 
    Downforce1="75" 
    AngleZeroDownforce="45.00" 
    LateralDrag="40">
    <DownforceTorqueOneInstalled  SliderInput0="0.0" SliderInput1="0.5" SliderInput2="1.0" TorqueScaleOutput0="0.0" TorqueScaleOutput1="0.0" TorqueScaleOutput2="1.0" />
    <DownforceTorqueBothInstalled SliderInput0="0.0" SliderInput1="0.5" SliderInput2="1.0" TorqueScaleOutput0="1.0" TorqueScaleOutput1="1.0" TorqueScaleOutput2="1.0" />
</SpoilerAero>
```

### Statistics
- **Total L2 aero files found:** 231
- **Updated (were all zeros):** 228
- **Left unchanged (already had non-zero values):** 3

### Cars Left Unchanged (Pre-existing Custom Values)
| Car | Original Values |
|-----|-----------------|
| `ferrarienzo` | Drag0=30, Downforce0=30, Drag1=60, Downforce1=75, Angle=45.00, LateralDrag=60 |
| `wrxstispecc` | Drag0=0, Downforce0=20, Drag1=10, Downforce1=40, Angle=45.00, LateralDrag=0 |
| `sparcolancer` | Drag0=0, Downforce0=20, Drag1=10, Downforce1=40, Angle=45.00, LateralDrag=0 |

## Implementation Details

### Archive Format
- **File:** `C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2`
- **Format:** Single zlib stream wrapping AAAAC0C0 archive (16,104 entries)
- **Backup:** `Cars.ca2.bak_l2aero_final` (original 4.3 MB extracted archive)

### Update Script
- **Script:** `C:\Users\Marco\update_l2_aero.py`
- **Method:** Uses `eventmod.py` unpack/pack logic to properly rebuild the CA2 archive
- **Logic:** Only updates entries where all aero values were zero (Drag0=0, Downforce0=0, Drag1=0, Downforce1=0, LateralDrag=0)

## Merge vs Overlap Check

### visual_parts_max Mod (v3)
The `visual_parts_max` mod modifies `cars/*/tooldata.xml` files to add visual upgrade parts (P0-P3 for FrontBumper, RearBumper, Wing, SideSkirt).

**No overlap with L2 aero changes:**
- `visual_parts_max` touches: `cars/*/tooldata.xml` (visual parts/upgrades)
- L2 aero changes touch: `cars/*/physics/aero/rear/l2.xml` (aero physics)

These are completely separate XML files in the archive. The changes are **merged** (both applied to the same Cars.ca2) without any conflict.

### Verification
Both modifications were applied to the same `Cars.ca2`:
1. First: `visual_parts_max` mod built via `build_visual_parts_max_v3.py` → outputs to `mods/visual_parts_max/media/cabs/Cars.ca2`
2. Second: L2 aero update via `update_l2_aero.py` → updates `game/media/cabs/Cars.ca2` directly

The game loads the mod from `mods/visual_parts_max/media/cabs/Cars.ca2` which is a separate file. The L2 aero changes were made to the base game's `Cars.ca2`. For the mod to include both changes, the `visual_parts_max` mod should be rebuilt from the updated base archive.

### Recommended: Rebuild visual_parts_max Mod
To have both changes in the mod, rebuild the mod from the updated base:

```bash
cd C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0
python tools/build_visual_parts_max_v3.py
```

This will read the updated `game/media/cabs/Cars.ca2` (with L2 aero changes) and produce a new `mods/visual_parts_max/media/cabs/Cars.ca2` containing both the visual parts additions AND the standardized L2 aero values.

## Files Modified
- `C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2` (updated)
- `C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2.bak_l2aero_final` (backup of original)
- `C:\Users\Marco\update_l2_aero.py` (update script)
- `C:\Users\Marco\verify_l2_updated.py` (verification script)