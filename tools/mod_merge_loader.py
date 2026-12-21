#!/usr/bin/env python3
"""Mod Merge Loader for Redline Recompiled.

Erstellt Mod-Patches, die nur die geänderten Chunks vs. Vanilla enthalten
(statt eines kompletten .ca2/.cab-Archivs), und merged mehrere Patches
zu einem einzigen Archiv.

Ein Patch-Verzeichnis sieht so aus:
    mods\\MeinMod\\
        media\\cabs\\Mega.ca2.bkg     <-- BKG1-Manifest (nur geänderte Chunks)
        media\\cabs\\Mega.ca2.0000    <-- Ersatz-Chunk 0 (roh, komprimiert)
        media\\cabs\\Mega.ca2.0007    <-- Ersatz-Chunk 7 (roh, komprimiert)

Befehle:
    patch  <vanilla.ca2> <modded.ca2> <out_mod_dir/>
           Erzeugt einen Patch mit nur den geänderten Chunks.

    merge  <patch_dir1> <patch_dir2> ... <out_dir/>
           Merged mehrere Patch-Verzeichnisse (späteres Verzeichnis gewinnt
           pro Chunk-Index).

    build  <vanilla.ca2> <patch_dir1> <patch_dir2> ... <out.ca2> <out.bkg>
           Baut ein komplettes Archiv aus Vanilla + Patches (späteres Patch
           gewinnt pro Chunk-Index). Das resultierende .ca2/.bkg kann direkt
           unter mods\<mod>\media\cabs\ abgelegt werden.

Hintergrund:
    Forzas BKGDINST-Tabelle (XBE-Section) prüft beim Start die Chunk-Hashes
    jedes installierten Archivs (hdd\Partition4\mega.cab etc.). Stimmt eine
    Hash nicht, wirft das Spiel einen dirty-disc-Fehler und lädt das Archiv
    nicht. mods_bkgdinst() in runtime/file.c patcht die BKGDINST-Tabelle im
    Speicher mit den Chunk-Metadaten aus den .bkg-Sidecars der aktiven Mods.
    Dieser Merge-Loader erlaubt es, dass mehrere Mods gleichzeitig Chunks
    desselben Archivs ersetzen – ohne dass je ein Mod ein komplettes Archiv
    vorhalten muss.
"""

import hashlib
import os
import re
import struct
import sys
import zlib

CHUNK_SIZE = 4 * 1024 * 1024  # 4 MiB
ALIGN = 2048
CA2_MAGIC = 0xC0C0AAAA
BKG_MAGIC = b"BKG1"
BKG_HEADER = "<4s2I"          # magic, version, chunk_count, last_ulen
BKG_ENTRY = "<2I20s"          # offset, comp_len, sha1(20 bytes)


# ---------------------------------------------------------------------------
# Archive helpers (zlib stream chain, same format as tools/eventmod.py)
# ---------------------------------------------------------------------------

def unpack_ca2(path):
    """Dekomprimiere eine .ca2/.cab-Datei in eine Liste von
    (offset_in_packed, comp_bytes, uncomp_bytes)-Tupeln."""
    raw = open(path, "rb").read()
    pos = 0
    chunks = []
    while pos < len(raw) and raw[pos : pos + 1] == b"\x78":
        z = zlib.decompressobj()
        u = z.decompress(raw[pos:])
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b"\0"))
        chunks.append((pos, raw[pos : pos + used], u))
        pos += used + pad
    data = b"".join(u for _, _, u in chunks)
    if struct.unpack_from("<I", data, 0)[0] != CA2_MAGIC:
        sys.exit(
            f"{path}: unexpected archive magic "
            f"0x{struct.unpack_from('<I', data, 0)[0]:08X} (expected 0x{CA2_MAGIC:08X})"
        )
    return chunks


def pack_ca2(archive_bytes, out_path):
    """Packe Archiv-Bytes in eine .ca2-Datei (Kette von zlib-Streams).
    Schreibt daneben out_path.bkg (BKG1-Manifest mit allen Chunk-Metadaten)."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    chunks = []
    pos = 0
    with open(out_path, "wb") as f:
        for off in range(0, len(archive_bytes), CHUNK_SIZE):
            chunk = archive_bytes[off : off + CHUNK_SIZE]
            co = zlib.compressobj(9)
            z = co.compress(chunk) + co.flush()
            pad = (-len(z)) % ALIGN
            chunks.append((pos, len(z), hashlib.sha1(chunk).digest()))
            f.write(z)
            if pad:
                f.write(b"\0" * pad)
            pos += len(z) + pad
    nchunks = len(chunks)
    last_ulen = len(archive_bytes) - (nchunks - 1) * CHUNK_SIZE if nchunks else 0
    with open(out_path + ".bkg", "wb") as bf:
        bf.write(struct.pack(BKG_HEADER, BKG_MAGIC, nchunks, last_ulen))
        for off, clen, sha1 in chunks:
            bf.write(struct.pack(BKG_ENTRY, off, clen, sha1))
    return chunks


def read_bkg(path):
    """Lese eine .bkg-Datei. Rückgabe: (chunk_count, last_ulen, [(offset, clen, sha1), ...])"""
    data = open(path, "rb").read()
    if len(data) < 12:
        return 0, 0, []
    magic, cn, last_ulen = struct.unpack_from(BKG_HEADER, data, 0)
    if magic != BKG_MAGIC:
        return 0, 0, []
    entries = []
    for i in range(cn):
        off, clen, sha1 = struct.unpack_from(BKG_ENTRY, data, 12 + i * 28)
        entries.append((off, clen, sha1))
    return cn, last_ulen, entries


def write_bkg(path, entries, last_ulen):
    """Schreibe eine .bkg-Datei mit den gegebenen Chunk-Einträgen."""
    with open(path, "wb") as bf:
        bf.write(struct.pack(BKG_HEADER, BKG_MAGIC, len(entries), last_ulen))
        for off, clen, sha1 in entries:
            bf.write(struct.pack(BKG_ENTRY, off, clen, sha1))


# ---------------------------------------------------------------------------
# Chunk-file naming for patches
# ---------------------------------------------------------------------------

def chunk_data_path(patch_dir, archive_base, chunk_index):
    """Pfad zur Chunk-Ersatzdatei: <archive_base>.<chunk_index:04d>"""
    return os.path.join(patch_dir, f"{archive_base}.{chunk_index:04d}")


def archive_base_of(path):
    """Basisname ohne .ca2/.cab-Erweiterung."""
    for ext in (".ca2", ".cab"):
        if path.lower().endswith(ext):
            return path[: -len(ext)]
    return path


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_patch(vanilla_path, modded_path, output_dir):
    """Erzeuge einen Patch mit nur den geänderten Chunks."""
    vanilla = unpack_ca2(vanilla_path)
    modded = unpack_ca2(modded_path)

    if len(vanilla) != len(modded):
        sys.exit(
            f"chunk count mismatch: vanilla has {len(vanilla)}, modded has {len(modded)}"
        )

    os.makedirs(output_dir, exist_ok=True)
    base = os.path.basename(vanilla_path)  # z.B. "Mega.ca2" (Erweiterung behalten: runtime erwartet Mega.ca2.bkg)

    bkg_entries = []   # (offset, clen, sha1) for changed chunks
    changed = 0
    last_ulen = 0

    for i, ((voff, vcomp, vunc), (moff, mcomp, munc)) in enumerate(zip(vanilla, modded)):
        if vunc != munc:
            cpath = chunk_data_path(output_dir, base, i)
            with open(cpath, "wb") as f:
                f.write(mcomp)
            bkg_entries.append((voff, len(mcomp), hashlib.sha1(munc).digest()))
            changed += 1
        last_ulen = len(munc)

    write_bkg(os.path.join(output_dir, base + ".bkg"), bkg_entries, last_ulen)
    print(
        f"[mod-merge-loader] patch: {changed}/{len(vanilla)} chunks changed -> {output_dir}"
    )


def _patch_entries(patch_dir):
    """Liest ein Patch-Verzeichnis und gibt zurück:
    (archive_base, [(chunk_index, offset, clen, sha1, cpath), ...])
    
    Die Ersatzdateien heißen <archive_base>.XXXX (XXXX = Archiv-Chunk-Index).
    Wir matchen sie zu den .bkg-Einträgen per SHA-1 des dekomprimierten Chunks,
    sodass auch bei nicht aufeinanderfolgenden Chunk-Indizes die richtige
    Ersatzdatei gefunden wird.
    """
    bkg_path = None
    for fn in os.listdir(patch_dir):
        if fn.lower().endswith(".bkg"):
            bkg_path = os.path.join(patch_dir, fn)
            break
    if not bkg_path:
        return None, []

    cn, lu, entries = read_bkg(bkg_path)
    if cn == 0:
        return None, []

    bkg_name = os.path.basename(bkg_path)  # z.B. "Mega.ca2.bkg"
    if bkg_name.lower().endswith(".bkg"):
        bkg_name = bkg_name[:-4]  # -> "Mega.ca2" (Erweiterung behalten)
    archive_base = bkg_name

    # Baue Mapping: sha1(dekomprimiert) -> (chunk_index, cpath)
    # chunk_index wird aus dem Dateinamen <base>.XXXX geparst.
    chunk_by_sha1 = {}
    for fn in os.listdir(patch_dir):
        if fn.lower().endswith(".bkg"):
            continue
        cpath = os.path.join(patch_dir, fn)
        if not os.path.isfile(cpath):
            continue
        # Parse chunk index from filename: <archive_base>.XXXX (z.B. "Mega.ca2.0000")
        m = re.match(r".*\.(\d{4})$", fn)
        chunk_index = int(m.group(1)) if m else None
        try:
            with open(cpath, "rb") as f:
                comp = f.read()
            u = zlib.decompress(comp)
            chunk_by_sha1[hashlib.sha1(u).digest()] = (chunk_index, cpath)
        except Exception:
            continue

    result = []
    for off, clen, sha1 in entries:
        entry = chunk_by_sha1.get(sha1)
        if entry:
            chunk_index, cpath = entry
            result.append((chunk_index, off, clen, sha1, cpath))

    return archive_base, result


def cmd_merge(patch_dirs, output_dir):
    """Merged mehrere Patch-Verzeichnisse (späteres Verzeichnis gewinnt pro Chunk-Offset)."""
    merged = {}  # offset -> (cpath, offset, clen, sha1)
    last_ulen = 0
    archive_base = None

    for patch_dir in patch_dirs:
        base, entries = _patch_entries(patch_dir)
        if base is None:
            continue
        archive_base = base
        # last_ulen vom letzten Patch übernehmen
        bkg_path = None
        for fn in os.listdir(patch_dir):
            if fn.lower().endswith(".bkg"):
                bkg_path = os.path.join(patch_dir, fn)
                break
        if bkg_path:
            _, lu, _ = read_bkg(bkg_path)
            last_ulen = lu

        for chunk_index, off, clen, sha1, cpath in entries:
            merged[off] = (cpath, off, clen, sha1, chunk_index)

    os.makedirs(output_dir, exist_ok=True)
    if archive_base is None:
        sys.exit("merge: keine .bkg-Dateien in den Patch-Verzeichnissen gefunden")

    # Sortiere nach Offset und schreibe
    sorted_offs = sorted(merged.keys())
    out_entries = []
    for off in sorted_offs:
        cpath, _, clen, sha1 = merged[off]
        if os.path.isfile(cpath):
            with open(cpath, "rb") as f:
                chunk_data = f.read()
            out_cpath = chunk_data_path(output_dir, archive_base, len(out_entries))
            with open(out_cpath, "wb") as f:
                f.write(chunk_data)
            out_entries.append((off, len(chunk_data), sha1))

    write_bkg(os.path.join(output_dir, archive_base + ".bkg"), out_entries, last_ulen)
    print(
        f"[mod-merge-loader] merge: {len(out_entries)} chunks -> {output_dir}"
    )


def cmd_build(vanilla_path, patch_dirs, output_ca2, output_bkg):
    """Baue ein komplettes Archiv aus Vanilla + Patches (späteres Patch gewinnt)."""
    vanilla = unpack_ca2(vanilla_path)
    nchunks = len(vanilla)
    merged = list(vanilla)  # (offset, comp_bytes, uncomp_bytes)

    for patch_dir in patch_dirs:
        base, entries = _patch_entries(patch_dir)
        if base is None:
            continue

        for chunk_index, off, clen, sha1, cpath in entries:
            if chunk_index is None or chunk_index >= nchunks:
                continue
            if os.path.isfile(cpath):
                with open(cpath, "rb") as f:
                    chunk_data = f.read()
                u = zlib.decompress(chunk_data)
                voff, vcomp, vunc = merged[chunk_index]
                merged[chunk_index] = (voff, chunk_data, u)

    archive_bytes = b"".join(u for _, _, u in merged)
    pack_ca2(archive_bytes, output_ca2)
    # pack_ca2 schreibt schon output_ca2.bkg; wenn output_bkg anders heißt, kopieren
    if output_bkg != output_ca2 + ".bkg":
        import shutil
        shutil.copy(output_ca2 + ".bkg", output_bkg)
    print(
        f"[mod-merge-loader] build: {nchunks} chunks -> {output_ca2} (+ {output_bkg})"
    )


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]
    try:
        if cmd == "patch" and len(sys.argv) == 5:
            cmd_patch(sys.argv[2], sys.argv[3], sys.argv[4])
        elif cmd == "merge" and len(sys.argv) >= 4:
            cmd_merge(sys.argv[2:-1], sys.argv[-1])
        elif cmd == "build" and len(sys.argv) >= 6:
            cmd_build(sys.argv[2], sys.argv[3:-2], sys.argv[-2], sys.argv[-1])
        else:
            print("Unbekannter Befehl oder falsche Argumentanzahl")
            print(__doc__)
            sys.exit(1)
    except FileNotFoundError as e:
        sys.exit(f"[mod-merge-loader] datei nicht gefunden: {e}")
    except Exception as e:  # noqa: BLE001
        sys.exit(f"[mod-merge-loader] fehler: {e}")


if __name__ == "__main__":
    main()
