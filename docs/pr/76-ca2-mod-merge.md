# PR #76: CA2 mod system — runtime merge, launcher ordering, and mod tools

## Goal

Add a complete mod system for Forza Motorsport (recomp): launcher mod ordering with conflict reports, runtime merging of overlapping CA2 mods, and command-line tools for mod creation and conflict inspection.

## Problem

When multiple mods are installed:
- There was no way to see mod load order or detect conflicts between mods modifying the same CA2 archive members
- Only the last-loaded mod's changes took effect for overlapping CA2 members; earlier changes were silently lost
- Creating and testing mods required manual editing of CA2 archives with no tooling for conflict detection, patch creation, or integrity verification

## Changes

### 1. Launcher mod ordering and conflict reports (`launcher/launcher.cpp`)

- Added mod load-order display in the launcher UI
- Added conflict detection that reports when multiple mods modify the same CA2 archive members
- Mods are listed in load order with conflict indicators

### 2. Runtime merging of overlapping CA2 mods

#### `runtime/mod_merge.c` (new)

CA2 archive member merging by comparing each mod against the original archive. Includes:
- SHA1 implementation for archive member checksums
- CA2 member extraction and comparison
- Overlapping mod merging with load-order priority
- Output as a merged CA2 archive

#### `runtime/file.c`

- External declarations for `materialize_ca2()` and `merge_ca2()`
- `.ca2` and `.ca2.bkg` file filtering in the archive scan
- Output path generation for merged archives (`merged_<pid>_<i>.ca2`)
- Call to `materialize_ca2()` (single delta) or `merge_ca2()` (multiple mods)

#### `runtime/main.c`

- `mods_bkgdinst()` call after `kernel_init()` for background instanceing of mods
- Configuration string helper `cfg_str()` for mod settings

#### `third_party/zlib/zlib-1.3.1` (new)

zlib 1.3.1 sources for CA2 write support (compression/decompression of archive members).

#### `tools/build.py`

- zlib sources added to build include paths
- zlib files added to runtime sources (for bspatch and CA2 writing)
- zlib headers added to build dependencies

### 3. CA2 mod creation and conflict inspection tools (11 new files)

- `tools/ca2_archive.py` — CA2 archive read/write utility
- `tools/eventmod.py` — Event mod creation tool
- `tools/inspect_mod_conflicts.py` — Inspect conflicts between mods
- `tools/make_patch.py` — Create mod patches
- `tools/mod_merge_loader.py` — Load and merge mods
- `tools/test_mod_conflicts.py` — Test mod conflict detection
- `tools/test_mod_patches.py` — Test mod patch application
- `tools/test_mod_workflow.py` — Test end-to-end mod workflow
- `tools/test_native_merge.py` — Test native CA2 merge
- `tools/verify_mod.py` — Verify mod integrity
- `tools/verify_patch.py` — Verify patch integrity

## Basis

Based on `hle` (0.4). All changes are already in the current build. This branch serves as the PR-ready preparation for the upstream pull request.

## Related

Addresses issue #73 (CA2 mod overlap). Incorporates upstream branches: mod-manager, mod-runtime, mod-tools.
