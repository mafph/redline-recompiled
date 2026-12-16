# RelaxedEventRestrictions

Data-only mod and builder tool (`tools/eventmod.py`) for Redline Recompiled that relaxes Forza Motorsport championship/event restrictions in `Mega.ca2` without modifying any `recomp/*.c` files.

## How it works
- Series restrictions are stored as XML files (`events\<category>\serNNNNN.xml`, 84 series) inside `game\media\cabs\Mega.ca2`.
- `tools/eventmod.py` unpacks `Mega.ca2`, updates the `<Restrictions>` blocks, repacks the 4 MiB zlib stream chain, and writes a `.bkg` sidecar manifest (`BKG1`) with chunk offsets, compressed sizes, and SHA-1 hashes.
- At startup, `mods_bkgdinst()` in `runtime/file.c` patches the `BKGDINST` section in memory using the `.bkg` sidecars of active mods so Forza's cache installer (`hdd\Partition4\mega.cab`) accepts the modded archive without triggering a dirty-disc error.

## Quick start
```powershell
python tools/eventmod.py build
```
This creates:
- `mods\RelaxedEventRestrictions\media\cabs\Mega.ca2`
- `mods\RelaxedEventRestrictions\media\cabs\Mega.ca2.bkg`
- `mods\RelaxedEventRestrictions\README.md`

Toggle the mod in-game under **Main Menu → Recomp Settings → MODS** (`RelaxedEventRestrictions: ON/OFF`).

## Presets (`--preset`, comma-separated)
- **`relaxed` (default):** `classup + stocksub + nostock`
  - **`classup`**: Expands class restrictions using `<or>` blocks along the full hierarchy `D < C < B < A < S < GT < GTS < P1` (with `perfclass <> R` representing all street classes `D..S`).
  - **`stocksub`**: On `carid` cups that originally required `maxupgrade = 0`, keeps the car restriction and replaces `maxupgrade = 0` with `perfsubclass = <stock subclass>` (e.g. Lotus Exige Cup → `carid = 147; perfsubclass = B2`, TVR Tuscan Cup → `carid = 51; perfsubclass = A2`).
  - **`nostock`**: Removes remaining `maxupgrade = 0` restrictions.
- **`nomodel`**: Removes `carid`, `family`, and `make` restrictions (uses `perfclass <> R` if a block becomes empty).
- **`open`**: Clears all `<Restrictions>` blocks completely.
- **`none`**: Leaves restrictions unchanged (roundtrip verification).

## Listing & custom per-series rules (`--rules`)
List all 84 series and their current restrictions:
```powershell
python tools/eventmod.py list
python tools/eventmod.py list --archive mods\RelaxedEventRestrictions\media\cabs\Mega.ca2
```

Override specific series with `--rules rules.txt` (`|` separates `<or>` groups, `;` separates AND conditions):
```text
spec/ser00006   perfclass = B | perfclass = C
spec/ser00013   carid = 51 ; perfsubclass = A2
club/ser00008   none
```
