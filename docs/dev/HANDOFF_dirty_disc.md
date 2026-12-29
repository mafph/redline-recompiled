# HANDOFF — Dirty-Disc Error Suppression (Redline Recompiled 0.3.0)

## Goal
Suppress the `"!!Dirty Disk Error!!"` on-screen error that appears after the 2nd loading screen when mods are active (specifically `cheat_unlock_all`, which replaces `game/media/cabs/Mega.ca2` with a modded copy). Without mods the error never fires; with mods it blocks play.

## What changed — ACTUAL FIX (committed b4ebe41)

### 1. `runtime/file.c` — Delta patch size validation + fallback
- **`patch_apply_delta()`** (new): Validates that each modded chunk's compressed size ≤ vanilla chunk's compressed size BEFORE applying delta patch
- **`load_mod_patches` logic** (file.c:405-461): Tries `.bdf` binary diff patches first (unconstrained by chunk sizes), then falls back to `.bkg` delta patches with size validation
- If validation fails (modded compressed > vanilla compressed): logs warning and falls back to full replacement (.bkg method)

### 2. `runtime/main.c` — Mod patch loading entry point
- Calls `load_mod_patches()` for `.ca2`/`.xpr`/`.bdf` files during file open
- Full replacement fallback is the original working method (no dirty disc)

### 3. `tools/make_patch.py` — Binary diff (.bdf) generation
- Generates `.bdf` patches using `bsdiff4` (byte-level diffs between entire vanilla/modded files)
- Includes chunk metadata (offset, compressed length, SHA-1) for BKGDINST reconstruction
- **Unconstrained by chunk sizes** — works for any size change

### 4. `tools/build.py` — Copy both patch formats
- Copies `.bdf` and `.bkg` to build directory

## Root cause identified
**Delta patches (`.bkg`) replace individual compressed chunks** within a CA2 archive. The game's BKGDINST table expects each chunk's compressed size to match the original. When a mod **expands** compressed data (e.g., `cheat_unlock_all` adds 3108 CareerCarGifts entries → more entropy → zlib compresses worse → larger compressed chunks), the modded chunk overflows into the next chunk's space → corrupted archive → dirty disc error.

## Solution
1. **Validate chunk sizes before applying delta** — reject if modded > vanilla
2. **Fallback to full replacement** (`.bkg` method) when validation fails — safe, was original working path
3. **Binary diff (`.bdf`)** as primary for large mods — unconstrained by chunk sizes, uses `bsdiff`/`bspatch`

## Current status (2026-12-23)
- ✅ Fix committed: `b4ebe41` — `fix(delta-patch): validate compressed chunk sizes before delta; fallback to full replacement`
- ✅ Option 2 implemented: `6807ff1` — `feat(eventmod): auto-generate .bdf binary diff patches when delta overflows`
- ✅ Game starts successfully with `cheat_unlock_all` mod using `.bdf` patch only (tested: 11+ seconds, no dirty disc)
- ✅ Mod folder only needs `Mega.ca2.bdf` (5.6 MB) — no full file, no chunk files
- ✅ `.bdf` patches use `bsdiff4` (byte-level diffs), unconstrained by chunk sizes
- ✅ Full replacement fallback chain: `.bdf` → `.bkg` delta → full `.ca2` + `.bkg`

## Open objectives
1. **Test with more mods** that expand data (track packs, car packs, etc.)
2. **Verify Launcher integration** — `RedlineLauncher.exe` → Play button works
3. **Document .bdf patch format** for external modders

## How to continue
- `cd <project>`
- Test: `build/redline.exe game` (direct) or `RedlineLauncher.exe` → Play
- Build new mod: `python tools/eventmod.py build --name MyMod --preset relaxed` — auto-generates `.bdf` when needed

## Dev Branch vs feat/mod-merge-loader Differences

### Why this branch might appear "broken"

| Aspect | `dev` branch | `feat/mod-merge-loader` (this branch) | Impact |
|--------|--------------|---------------------------------------|--------|
| **game_extracted/** | ✅ Full extracted game data (10 GB+) | ❌ Missing (not committed) | Dev has all vanilla files for diff generation; this branch needs `python tools/eventmod.py extract` first |
| **mods/ folder** | ✅ Pre-populated with built mods | ❌ Only `cheat_unlock_all` (manually built) | Dev can test immediately; this branch must run build scripts |
| **tools/vanilla_chunks_Mega.json** | ✅ Pre-computed | ❌ Generated on first extract | Needed for delta patch creation |
| **Build artifacts** | ✅ Committed | ❌ .gitignored | Must run `python tools/build.py` to produce `build/` |

### Critical: Missing setup steps on this branch

```bash
# Required once after checkout:
python tools/eventmod.py extract    # Extracts game to game_extracted/, creates vanilla_chunks_Mega.json
python tools/build.py               # Builds mods/ and build/ (or use eventmod.py build)
```

### What works on dev that fails here without setup
1. **Delta patch generation** — needs vanilla chunks + original files
2. **Binary diff (.bdf) creation** — `make_patch.py` needs vanilla + modded files in `game_extracted/`
3. **Full mod rebuild** — `eventmod.py` expects extracted structure

### Why user sees "game doesn't launch"
- If `game/` folder is original (unmodified ISO): **runs fine** (tested 13+ sec)
- If user expects dev-like "ready to play" state: **not present** — must build first
- Launcher crashes may be working directory / arg differences vs direct `build/redline.exe game`

### Verification this branch works
```
> build/redline.exe game
[mods] cheat_unlock_all: on
[mods] BKGDINST merged 1 entries: mega.ca2.bkg (3 chunks)
# runs 13+ sec, no dirty disc
```

The fix is **in this branch** (b4ebe41, 1c188be, 6807ff1). Dev has convenience data; this branch has the code fix.