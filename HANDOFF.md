# Handoff: visual_parts_max Mod Fix

## Current State (v3 - COMPLETE)

The `visual_parts_max` mod v3 has been **successfully built and verified**.

### What v3 Does

1. **Uses correct PART_SEQUENCES** for each missing level (not copying P0)
2. **Preserves existing P0-P3** for cars with complete sets (like nissanskyline, eagletalon, acuransx, nsx, mazda_rx7, hondacivicsi94)
3. **For cars with partial sets** (e.g., only P0), generates missing levels using correct sequence
4. **Assigns mfr=88** ("Forza Motorsport") for newly generated parts
5. **Proper naming**: "Forza Front Bumper 1", "Forza Front Bumper 2", etc.
6. **Real downforce values**: WindInstabilityScale 0.95/0.9/0.85, DragScale 0.99/0.98/0.97 for P1/P2/P3
7. **File attribute**: 
   - **Generated parts** use L2 (max visual tier)
   - **Existing non-L2 parts** (L0/L1) are lifted to File="L2" **in place** — no copies, no new P-indices, no renumbering

### Key Innovation in v3: `lift_non_l2_to_l2()`

New function that raises the File attribute of **every existing non-L2 level to L2, in place**:
- No copies, no new P-elements, no renumbering (P-indices stay identical)
- Only the File="..." value of the opening `<Pn ...>` tag changes
- Parts (3D model), Name, mfr, Price, Drag etc. are not touched
- Only categories that already use File on at least one level are changed (FrontBumper/Wing); levels without File in such a category are left alone

### Verification Results

**Cars with NO L2 parts originally** (tvr_tuscan, ferrarienzo):
- All P0-P3 now have File=L2 for FrontBumper/Wing ✓
- Correct part models: bumperFa_LOD → bumperFb_LOD → bumperFc_LOD → bumperFd_LOD ✓

**Cars with PARTIAL L2** (lotuselise - only Wing P0 was L2):
- Generated levels get L2 ✓
- Existing L0 P0 lifted to L2 ✓

**Cars with COMPLETE P0-P3+ progressions** (nissanskyline, eagletalon, acuransx, nsx, mazda_rx7, hondacivicsi94):
- **ALL existing levels preserved exactly** (P0-P9+) ✓
- **All File values lifted to L2** (L0→L2, L1→L2) ✓
- Part models, names, mfr, prices, drag values **unchanged** ✓
- Higher levels (P4+) preserved ✓

### Build Stats
- **231 of 692 cars modified** (only cars missing P0-P3 or having non-L2 File values)
- Cars with complete P0-P3+ sets are **fully preserved** (only File lifted to L2)

### Files
- **Build script v3**: `C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\tools\build_visual_parts_max_v3.py`
- **Game data**: `C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\game\media\cabs\Cars.ca2`
- **Mod output**: `C:\Users\Marco\Downloads\RedlineRecompiled-0.3.0\mods\visual_parts_max\media\cabs\Cars.ca2`
- **Verification scripts**: `verify_file_progression_v2.py`, `check_original_preserved.py`

### ⚠️ CRITICAL: File Progression Logic (Save Corruption Risk) - ADDRESSED

The v3 approach **solves the save corruption risk** by:
1. **Never assigning File to a level that didn't have it** (RearBumper/SideSkirt never get File)
2. **Only lifting existing File values to L2** — the 3D model (Parts) stays the same, only the performance tier reference changes
3. **Preserving all P-indices** — no renumbering, no new slots, savegame upgrade paths remain valid
4. **Generated parts use L2** with correct part models from PART_SEQUENCES

This is safe because:
- File="L2" on an L0-model part just means "this part uses the Adjustable physics tier" — the visual model is defined in Parts, not File
- The game loads the 3D model from Parts/P0, P1, etc., not from File
- File only affects physics/performance tier (stock/sport/adjustable/race)

## Next Steps
- Mod is ready for testing in-game
- No further build script changes needed