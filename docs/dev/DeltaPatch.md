# Delta-Patch Support — Learnings & Implementation

## Problem

Beim Laden des Spiels mit **nur** einem Delta-Patch (keine anderen Mods) trat ein "dirty-disc"-Fehler auf. Das Spiel ließ sich nicht starten.

## Root Cause

Die Funktion `mod_delta_bkg_path()` in `runtime/file.c` suchte nach der `.bkg`-Sidecar-Datei unter dem Pfad, der noch das Laufwerkspräfix `D:\` enthielt:

```
mods\DeltaPatch\D:\Media\cabs\mega.ca2.bkg   ← falsch (Datei existiert nicht)
```

Währenddessen entfernt `mods_bkgdinst()` das `D:\` vor dem Aufruf von `mod_bkg_paths()` via `src + 2` und sucht korrekt unter:

```
mods\DeltaPatch\Media\cabs\mega.ca2.bkg   ← richtig
```

Daher wurde die `.bkg`-Datei nie gefunden, der Delta-Patch nie angewendet, und beim späteren Hash-Vergleich im BKGDINST-Teil stimmten die Chunk-Hashes nicht überein (vanilla vs. modded) → dirty-disc-Fehler.

## Fix

In `mod_delta_bkg_path()` wird das `D:\`-Präfix (falls vorhanden) vor dem Pfadaufbau entfernt:

```c
const char *rel2 = rel;
if (rel2[0] && rel2[1] == ':' && rel2[2] == '\\') rel2 += 3;
snprintf(p, sizeof p, "%s\\%s\\%s", mods_dir, g_mod_name[i], rel2);
```

## BKGDINST-Struktur (XBE-Section)

Die `BKGDINST`-Section im XBE enthält pro Datei eine Chunk-Tabelle mit 20-Byte SHA-1-Hashes der **dekomprimierten** Chunk-Daten:

- Offset 0: version (1)
- Offset 4: total size
- Offset 8: nfiles
- Offset 12: nchunks
- Offset 16: strsize
- Dann: `nfiles × 20` Bytes File-Entries (name_off, cstart, cn, last)
- Dann: `nchunks × 28` Bytes Chunk-Entries (offset, compressed_len, hash[20])
- Dann: String-Tabelle

Der SHA-1-Hash im Chunk-Entry ist der Hash der **dekomprimierten** Chunk-Daten (nicht der komprimierten Bytes).

## Delta-Patch Dateiformat

Ein Delta-Patch-Mod besteht aus:

1. `<name>.ca2.bkg` — BKG1-Manifest:
   - Magic "BKG1" (4 bytes)
   - chunk count (uint32 LE)
   - pro Chunk: offset (uint32 LE), compressed_len (uint32 LE), hash[20] (SHA-1 der dekomprimierten Daten)
2. `<name>.ca2.0000` — komprimierte Ersatzdaten für Chunk 0 (roh, exakt `compressed_len` Bytes)

Namenskonvention: Die `.bkg`-Datei behält die Endung `.ca2` bei (`Mega.ca2.bkg`), die Chunk-Ersatzdatei heisst `<bkg_pfad_ohne_.bkg>.XXXX` (`Mega.ca2.0000`). Dies stimmt mit der Namenskonvention in `mods_bkgdinst()` überein (die ebenfalls `.bkg` an den rel-Pfad mit `.ca2`-Endung anhängt).

## Laufzeit-Ablauf

1. `mods_bkgdinst()` wird beim Start aufgerufen, parses die BKGDINST-Section aus dem XBE im Speicher, sucht für jede Datei mit `D:\`-Präfix `.bkg`-Sidecars über alle aktiven Mods, merged Chunk-Einträge nach Offset übereinstimmend (spätere Mods gewinnen), schreibt die merged-Tabelle zurück in den Speicher.
2. `open_file()` für `\Device\CdRom0\...`: wenn kein `mod_file()`-Ersatz existiert aber eine `.bkg`-Sidecar via `mod_delta_bkg_path()` gefunden wird, wird `apply_delta_patch()` aufgerufen.
3. `apply_delta_patch()` liest die Originaldatei vollständig in Memory, parst das BKG1-Manifest, überschreibt die angegebenen Offsets mit den `.XXXX`-Ersatzdaten, gibt den gepatchten Buffer zurück.
4. `rw()` liest aus `mem_buf` statt vom Disk-Handle, wenn `delta_patched` gesetzt wurde.
5. `file_close()` gibt `mem_buf` frei. `NtQuery/SetInformationFile` behandeln `mem_buf` via `mem_pos`.

## Build

```bash
python tools/build.py --runtime
```

Erzeugt `build\redline.exe`.

## Mod-Struktur (beispielhaft DeltaPatch)

```
mods\DeltaPatch\
  media\cabs\
    Mega.ca2.bkg       (40 Bytes, BKG1 + 1 Chunk-Eintrag)
    Mega.ca2.0000      (3.862.151 Bytes, komprimierter Chunk 0 Ersatz)
```

Der Patch ist "delta-only": nur Chunk 0 von `Mega.ca2` wird ersetzt (die Rarity-XMLs mit `CareerCarGift="true"`), Chunks 1 und 2 bleiben vom Original.

## Wichtige Hinweise

- Die `.bkg`-Datei muss exakt denselben Namen haben wie die Originaldatei inklusive `.ca2`-Endung, sonst findet `mod_bkg_paths()` sie nicht (übereinstimmend mit `mods_bkgdinst()`).
- Der SHA-1 im `.bkg`-Manifest muss der Hash der **dekomprimierten** Chunk-Daten sein (gleiches Format wie BKGDINST).
- Bei mehreren Mods mit `.bkg`-Sidecars für dieselbe Datei+Offset gewinnt der später alphabetisch sortierte Mod.
- `mod_delta_bkg_path()` gibt nur den **ersten** gefundenen Mod zurück (für Delta-Patch reicht einer). `mod_bkg_paths()` gibt alle zurück (für BKGDINST-Merge).