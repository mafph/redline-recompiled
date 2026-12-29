# Delta Patch Fix: Proper Binary Diff (Option 2)

## Problem Summary

Current delta patch format (`.bkg` manifest + compressed chunk files) **only works when modified chunks compress to the exact same compressed sizes as vanilla chunks**. Since modified content has different compression ratios, chunk boundaries shift, causing:
- Modded chunks overwrite into adjacent vanilla chunks
- Corrupted in-memory archive
- Game "dirty disc" errors (checksum/hash failures)

## Solution: Switch to bsdiff / xdelta3

### Why bsdiff/xdelta?
- **Handles insertions/deletions**: Binary diffs encode byte-level changes, not chunk replacements
- **No chunk boundary dependency**: Works regardless of compression ratios
- **Smaller patches**: Only stores actual differences
- **Battle-tested**: Used by Chrome, Android, Firefox, Steam, etc.

### Implementation Plan

#### 1. New Patch Format (`.bdf` - Binary Delta File)
```
Magic: "BDF1" (4 bytes)
Version: uint16
Vanilla SHA-256: 32 bytes (verify we're patching the right file)
Patch data: bsdiff-format stream
```

#### 2. Build Script Changes (`tools/build_cheat.py` + new `tools/make_patch.py`)
```python
# Instead of pack_ca2() → .bkg + .XXXX chunks
# Generate bsdiff patch:
import subprocess
subprocess.run(["bsdiff", vanilla_ca2, modded_ca2, patch_bdf], check=True)
```

#### 3. Runtime Changes (`recomp/file.c`)
```c
// New function: apply_binary_diff()
static int apply_binary_diff(const char *vanilla_path, const char *patch_path, uint8_t **out_buf, size_t *out_len) {
    // Load vanilla file
    // Load patch file  
    // Call bspatch (or xdelta3 decode)
    // Return patched buffer
}

// In open_file(): if .bdf exists for this file, use binary diff instead of chunk replacement
```

#### 4. Dependencies
- **bsdiff**: Public domain, ~200 lines C, no deps
  - Source: https://github.com/mendsley/bsdiff
  - Or embed `bsdiff.c` + `bspatch.c` directly in `recomp/`
- **Alternative**: xdelta3 (BSD license, more features, larger)

#### 5. Migration Strategy
- Keep `.bkg` support for existing mods (backward compat)
- New mods use `.bdf` 
- Runtime tries `.bdf` first, falls back to `.bkg`

## Files to Modify

| File | Change |
|------|--------|
| `tools/make_patch.py` | New script: generates `.bdf` from vanilla + modded |
| `tools/build_cheat.py` | Call `make_patch.py` instead of `pack_ca2()` |
| `recomp/file.c` | Add `apply_binary_diff()`, integrate in `open_file()` |
| `recomp/bsdiff.c` + `recomp/bspatch.c` | Embed bsdiff source (or link) |
| `recomp/build.py` | Add bsdiff to build |

## Testing

1. Generate patch: `python tools/make_patch.py game/media/cabs/Mega.ca2 mods/.../Mega.ca2 mods/.../Mega.bdf`
2. Verify: `bspatch game/media/cabs/Mega.ca2 test_output.ca2 mods/.../Mega.bdf`
3. Compare: `test_output.ca2` == `mods/.../Mega.ca2`
4. Run game with new patch format

## References

- bsdiff paper: http://www.daemonology.net/bsdiff/bsdiff.pdf
- bsdiff source: https://github.com/mendsley/bsdiff
- xdelta3: http://xdelta.org/