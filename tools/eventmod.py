"""Build a data-only event-restriction mod for Forza Motorsport (Mega.ca2).

Mega.ca2 is a chain of 4 MiB zlib streams (each zero-padded to a 2048-byte boundary)
wrapping an AAAAC0C0 archive. Series restrictions live in `events\\<cat>\\serNNNNN.xml`
inside that archive, so placing a modified Mega.ca2 under:
    mods\\RelaxedEventRestrictions\\media\\cabs\\Mega.ca2
relaxes championship restrictions without touching recomp/*.c or runtime/*.c.

Presets (--preset, comma-separated, default: relaxed):
    none     keep restrictions unchanged (roundtrip test)
    relaxed  classup + stocksub + nostock (keeps car/family/make restrictions)
    open     clear every <Restrictions> block (no restrictions at all)
    classup  allow lower classes (D < C < B < A < S) wherever `perfclass = X` is set
    stocksub replace `maxupgrade` on `carid` cups with `perfsubclass = <stock subclass>`
    nostock  remove remaining `maxupgrade` restrictions
    nomodel  remove `carid`, `family`, `make` (uses `perfclass <> R` if empty)

Rules file (--rules FILE, applied after presets, overrides per series):
    # comment (supports perfsubclass = B2, D4..S1, GT, GTS, P1, etc.)
    spec/ser00006   perfclass = B ; perfclass = C
    club/ser00008   none
"""

import argparse
import hashlib
import os
import re
import struct
import sys
import zlib

MAGIC = 0xC0C0AAAA
CHUNK_SIZE = 4 * 1024 * 1024
ALIGN = 2048
CLASSES = ["D", "C", "B", "A", "S"]
R_SUBCLASSES = ["GT", "GTS", "P1"]

SERIES_RE = re.compile(r"^events\\([^\\]+)\\(ser\d+)\.xml$", re.IGNORECASE)
TITLE_RE = re.compile(r'<series\b[^>]*\bdisplayname="([^"]*)"')
BLOCK_RE = re.compile(r"(<Restrictions>)(.*?)(</Restrictions>)", re.DOTALL)
OR_RE = re.compile(r"<or>(.*?)</or>", re.DOTALL | re.IGNORECASE)
RESTR_RE = re.compile(
    r'<Restriction\s+Attrib="([^"]*)"\s+Func="([^"]*)"\s+Value="([^"]*)"\s*/>'
)


def unpack_ca2(path):
    raw = open(path, "rb").read()
    pos = 0
    out = []
    while pos < len(raw) and raw[pos : pos + 1] == b"\x78":
        z = zlib.decompressobj()
        out.append(z.decompress(raw[pos:]))
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b"\0"))
        pos += used + pad
    data = b"".join(out)
    if struct.unpack_from("<I", data, 0)[0] != MAGIC:
        sys.exit(f"{path}: unexpected archive magic")
    return data


def pack_ca2(archive_bytes, out_path):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    chunks = []
    last_ulen = 0
    pos = 0
    with open(out_path, "wb") as f:
        for off in range(0, len(archive_bytes), CHUNK_SIZE):
            chunk = archive_bytes[off : off + CHUNK_SIZE]
            last_ulen = len(chunk)
            comp = zlib.compressobj(9)
            z = comp.compress(chunk) + comp.flush()
            pad = (-len(z)) % ALIGN
            chunks.append((pos, len(z), hashlib.sha1(chunk).digest()))
            f.write(z)
            if pad:
                f.write(b"\0" * pad)
            pos += len(z) + pad
    with open(out_path + ".bkg", "wb") as bf:
        bf.write(struct.pack("<4s2I", b"BKG1", len(chunks), last_ulen))
        for off, clen, sha1 in chunks:
            bf.write(struct.pack("<2I20s", off, clen, sha1))


def build_ca2_delta(src_ca2, archive_bytes, out_dir, base_name):
    """Build a delta patch for a CA2 file.

    Compares the original CA2 (decompressed chunk by chunk, each chunk = 4 MiB
    uncompressed) with the modified archive_bytes (split into 4 MiB chunks).
    Writes only the changed chunks as <base_name>.ca2.bkg manifest +
    <base_name>.ca2.XXXX replacement files. No full <base_name>.ca2 is written,
    so the runtime's delta-patch path (apply_delta_patch) is used instead of
    mod_file() full-file replacement.

    Args:
        src_ca2: Path to the original CA2 file (used for chunk file offsets).
        archive_bytes: Modified archive bytes (header + body).
        out_dir: Output directory (e.g. mods/cheat_unlock_all/media/cabs).
        base_name: Base name without extension (e.g. "Mega" -> Mega.ca2.bkg,
                   Mega.ca2.0000).

    Returns:
        List of changed chunk indices.
    """
    raw = open(src_ca2, "rb").read()

    # Decompress original chunk by chunk
    orig_chunks = []  # list of (uncompressed_data, file_offset)
    pos = 0
    while pos < len(raw) and raw[pos:pos + 1] == b"\x78":
        z = zlib.decompressobj()
        u = z.decompress(raw[pos:])
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b"\0"))
        orig_chunks.append((u, pos))
        pos += used + pad

    # Split modified archive into 4 MiB chunks (same boundaries as original)
    new_chunks = []
    for off in range(0, len(archive_bytes), CHUNK_SIZE):
        new_chunks.append(archive_bytes[off:off + CHUNK_SIZE])

    # Compare and write changed chunks
    os.makedirs(out_dir, exist_ok=True)
    changed = []

    for i in range(max(len(orig_chunks), len(new_chunks))):
        orig_u = orig_chunks[i][0] if i < len(orig_chunks) else b""
        new_u = new_chunks[i] if i < len(new_chunks) else b""

        if orig_u != new_u:
            comp = zlib.compress(new_u, 9)
            sha1 = hashlib.sha1(new_u).digest()

            # Write replacement chunk data
            xxxx_path = os.path.join(out_dir, f"{base_name}.ca2.{i:04d}")
            with open(xxxx_path, "wb") as f:
                f.write(comp)

            # File offset in original CA2 (for .bkg entry; apply_delta_patch
            # writes to buf[off] where buf is the original file)
            file_off = orig_chunks[i][1] if i < len(orig_chunks) else 0
            changed.append((i, file_off, comp, new_u, sha1))

    # Write .bkg with only changed chunks (BKG1 header + per-chunk entries)
    bkg_path = os.path.join(out_dir, f"{base_name}.ca2.bkg")
    # last_ulen = uncompressed size of the last chunk of the modified archive.
    # mods_bkgdinst() validates hdr[2] >= 1, so this must be non-zero.
    last_ulen = len(archive_bytes) % CHUNK_SIZE or CHUNK_SIZE
    with open(bkg_path, "wb") as bf:
        bf.write(struct.pack("<4s2I", b"BKG1", len(changed), last_ulen))
        for idx, off, comp, new_u, sha1 in changed:
            bf.write(struct.pack("<2I20s", off, len(comp), sha1))

    return [c[0] for c in changed]


def make_bkg_bytes(ca2_path):
    raw = open(ca2_path, "rb").read()
    pos = 0
    chunks = []
    last_ulen = 0
    while pos < len(raw) and raw[pos : pos + 1] == b"\x78":
        z = zlib.decompressobj()
        u = z.decompress(raw[pos:])
        used = len(raw) - pos - len(z.unused_data)
        pad = len(z.unused_data) - len(z.unused_data.lstrip(b"\0"))
        last_ulen = len(u)
        chunks.append((pos, used, hashlib.sha1(u).digest()))
        pos += used + pad
    out = bytearray(struct.pack("<4s2I", b"BKG1", len(chunks), last_ulen))
    for off, clen, sha1 in chunks:
        out.extend(struct.pack("<2I20s", off, clen, sha1))
    return bytes(out)


def parse_archive(data):
    count = struct.unpack_from("<I", data, 8)[0]
    names_at = 0x12E + 24 * count + 4
    entries = []
    for i in range(count):
        h, off, stored, size, name_off, hdr = struct.unpack_from("<6I", data, 0x12E + 24 * i)
        end = data.find(b"\0", names_at + name_off)
        name = data[names_at + name_off : end].decode("latin-1")
        entries.append([i, h, off, stored, size, name_off, hdr, name])
    return count, entries


def short_name(name):
    m = SERIES_RE.match(name)
    return f"{m.group(1).lower()}/{m.group(2).lower()}" if m else None


def parse_restrictions(text):
    m = BLOCK_RE.search(text)
    if not m:
        return None
    body = m.group(2)
    ors = OR_RE.findall(body)
    if ors:
        return [g for g in (RESTR_RE.findall(o) for o in ors) if g]
    items = RESTR_RE.findall(body)
    return [items] if items else []


def format_restrictions(groups):
    if not groups:
        return "\r\n\t"
    if len(groups) == 1:
        lines = [
            f'\t\t<Restriction Attrib="{a}" Func="{f}" Value="{v}" />'
            for a, f, v in groups[0]
        ]
        return "\r\n" + "\r\n".join(lines) + "\r\n\t"
    parts = []
    for grp in groups:
        lines = [
            f'\t\t<Restriction Attrib="{a}" Func="{f}" Value="{v}" />'
            for a, f, v in grp
        ]
        parts.append("\t\t<or>\r\n" + "\r\n".join(lines) + "\r\n\t\t</or>")
    return "\r\n" + "\r\n".join(parts) + "\r\n\t"


def replace_restrictions(text, groups):
    m = BLOCK_RE.search(text)
    if not m:
        sys.exit("missing <Restrictions> block in series XML")
    body = format_restrictions(groups)
    return text[: m.start(2)] + body + text[m.end(2) :]


def load_car_subclasses(data, entries):
    files = {}
    for _, _, off, stored, size, _, _, name in entries:
        nl = name.lower()
        if nl in ("forzadb\\cardb\\performancesubclass.dat", "forzadb\\cardb\\gamecars.dat"):
            raw = data[off : off + stored]
            files[nl] = zlib.decompress(raw) if stored < size else raw
    sub = files["forzadb\\cardb\\performancesubclass.dat"]
    sub_map = {
        struct.unpack_from("<I", sub, o)[0]: sub[o + 12 : sub.find(b"\0", o + 12)].decode("latin-1")
        for o in range(0, len(sub), 28)
    }
    gc = files["forzadb\\cardb\\gamecars.dat"]
    return {
        str(struct.unpack_from("<I", gc, o)[0]): sub_map[struct.unpack_from("<I", gc, o + 0x64)[0]]
        for o in range(0, len(gc), 176)
    }


def apply_presets(groups, presets, car_subclasses=None):
    expanded_presets = []
    for p in presets:
        if p == "relaxed":
            expanded_presets.extend(["classup", "stocksub", "nostock"])
        else:
            expanded_presets.append(p)
    out = [list(g) for g in groups]
    for p in expanded_presets:
        if p == "none":
            continue
        elif p == "open":
            out = []
        elif p == "classup":
            new_out = []
            seen_grp = set()
            def add_grp(g):
                sig = tuple((a.lower(), f, v) for a, f, v in g)
                if sig not in seen_grp:
                    seen_grp.add(sig)
                    new_out.append(g)
            for grp in out:
                pc = next((i for i, (a, f, v) in enumerate(grp) if a.lower() == "perfclass" and f == "=" and v in CLASSES), None)
                ps = next((i for i, (a, f, v) in enumerate(grp) if a.lower() == "perfsubclass" and f == "=" and v in R_SUBCLASSES), None)
                if pc is not None:
                    v = grp[pc][2]
                    idx = CLASSES.index(v)
                    for lv in reversed(CLASSES[: idx + 1]):
                        g2 = list(grp)
                        g2[pc] = (grp[pc][0], "=", lv)
                        add_grp(g2)
                elif ps is not None:
                    v = grp[ps][2]
                    idx = R_SUBCLASSES.index(v)
                    for lv in reversed(R_SUBCLASSES[: idx + 1]):
                        g2 = list(grp)
                        g2[ps] = (grp[ps][0], "=", lv)
                        add_grp(g2)
                    g2 = list(grp)
                    g2[ps] = ("perfclass", "<>", "R")
                    add_grp(g2)
                else:
                    add_grp(grp)
            out = new_out
        elif p == "stocksub":
            new_out = []
            for grp in out:
                has_max = any(a.lower() == "maxupgrade" for a, _, _ in grp)
                cids = [v for a, f, v in grp if a.lower() == "carid" and f == "="]
                if has_max and cids:
                    g2 = [(a, f, v) for a, f, v in grp if a.lower() != "maxupgrade"]
                    seen = {(a.lower(), f, v) for a, f, v in g2}
                    for cid in cids:
                        if car_subclasses and cid in car_subclasses:
                            sc = car_subclasses[cid]
                            if ("perfsubclass", "=", sc) not in seen:
                                g2.append(("perfsubclass", "=", sc))
                                seen.add(("perfsubclass", "=", sc))
                    if g2:
                        new_out.append(g2)
                else:
                    new_out.append(grp)
            out = new_out
        elif p == "nostock":
            out = [g2 for g2 in ([(a, f, v) for a, f, v in grp if a.lower() != "maxupgrade"] for grp in out) if g2]
        elif p == "nomodel":
            had = len(out) > 0
            out = [g2 for g2 in ([(a, f, v) for a, f, v in grp if a.lower() not in ("carid", "family", "make")] for grp in out) if g2]
            if had and not out:
                out = [[("perfclass", "<>", "R")]]
        else:
            sys.exit(f"unknown preset: {p}")
    return out


def parse_rules_file(path):
    rules = {}
    with open(path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                sys.exit(f"{path}:{lineno}: expected '<series> <rules>'")
            key, rest = parts[0].lower(), parts[1].strip()
            if rest.lower() == "none":
                rules[key] = []
                continue
            or_parts = [p.strip() for p in rest.split("|") if p.strip()]
            groups = []
            for op in or_parts:
                items = []
                for tok in op.split(";"):
                    tok = tok.strip()
                    if not tok:
                        continue
                    m = re.match(r"^(\S+)\s*(=|<>|<=|>=|<|>)\s*(.+)$", tok)
                    if not m:
                        sys.exit(f"{path}:{lineno}: invalid rule '{tok}'")
                    a, fn, val = m.group(1), m.group(2), m.group(3).strip()
                    al = a.lower()
                    if fn not in ("=", "<", "<=", ">", "<>"):
                        sys.exit(f"{path}:{lineno}: unsupported func '{fn}'")
                    if al == "year" and fn != "<":
                        sys.exit(f"{path}:{lineno}: year only supports '<' in game UI")
                    if al == "perfclass" and fn not in ("=", "<>"):
                        sys.exit(f"{path}:{lineno}: perfclass only supports '=' or '<>' in game UI")
                    if al == "perfsubclass" and fn != "=":
                        sys.exit(f"{path}:{lineno}: perfsubclass only supports '=' in game UI")
                    if al in ("maxupgrade", "carid", "family", "make", "region", "location",
                              "drivetrain", "engineplacement", "body") and fn != "=":
                        sys.exit(f"{path}:{lineno}: {a} only supports '=' in game UI")
                    items.append((a, fn, val))
                if items:
                    groups.append(items)
            if len(groups) == 1 and "|" not in rest:
                eq_attrs = [a.lower() for a, fn, _ in groups[0] if fn == "="]
                if len(eq_attrs) > 1 and len(set(eq_attrs)) == 1:
                    groups = [[it] for it in groups[0]]
            rules[key] = groups
    return rules


def cmd_list(args):
    data = unpack_ca2(args.archive)
    _, entries = parse_archive(data)
    rows = []
    for _, _, off, stored, size, _, _, name in entries:
        sn = short_name(name)
        if not sn:
            continue
        raw = data[off : off + stored]
        xml = (zlib.decompress(raw) if stored < size else raw).decode("latin-1")
        tm = TITLE_RE.search(xml)
        title = tm.group(1) if tm else "?"
        groups = parse_restrictions(xml) or []
        rstr = " | ".join("; ".join(f"{a} {f} {v}" for a, f, v in grp) for grp in groups)
        rows.append((sn, title, rstr))
    for sn, title, rstr in sorted(rows):
        print(f"{sn} | {title} | {rstr}")


def cmd_build(args):
    data = unpack_ca2(args.archive)
    count, entries = parse_archive(data)
    presets = [p.strip() for p in args.preset.split(",") if p.strip()]
    rules = parse_rules_file(args.rules) if args.rules else {}
    car_subclasses = load_car_subclasses(data, entries)

    known_series = {short_name(e[7]) for e in entries if short_name(e[7])}
    for k in rules:
        if k not in known_series:
            sys.exit(f"unknown series in rules file: {k}")

    out_path = args.out or os.path.join("mods", args.name, "media", "cabs", "Mega.ca2")

    by_offset = sorted(entries, key=lambda e: e[2])
    first_off = by_offset[0][2]
    prefix = bytearray(data[:first_off])

    new_blobs = {}
    modified = 0
    for e in by_offset:
        idx, h, off, stored, size, name_off, hdr, name = e
        sn = short_name(name)
        raw = data[off : off + stored]
        if sn and (presets != ["none"] or sn in rules):
            xml = (zlib.decompress(raw) if stored < size else raw).decode("latin-1")
            groups = parse_restrictions(xml)
            if groups is None:
                sys.exit(f"{sn}: missing <Restrictions> block")
            new_groups = apply_presets(groups, presets, car_subclasses)
            if sn in rules:
                new_groups = rules[sn]
            if new_groups != groups:
                new_xml = replace_restrictions(xml, new_groups)
                new_raw = new_xml.encode("latin-1")
                comp = zlib.compress(new_raw, 9)
                if len(comp) < len(new_raw):
                    new_blobs[idx] = (comp, len(comp), len(new_raw))
                else:
                    new_blobs[idx] = (new_raw, len(new_raw), len(new_raw))
                modified += 1
                continue
        new_blobs[idx] = (raw, stored, size)

    body = bytearray()
    cur_off = first_off
    total_size = 0
    for e in by_offset:
        idx = e[0]
        blob, nstored, nsize = new_blobs[idx]
        e[2] = cur_off
        e[3] = nstored
        e[4] = nsize
        body.extend(blob)
        cur_off += len(blob)
        total_size += nsize

    for e in entries:
        idx, h, off, stored, size, name_off, hdr, _ = e
        struct.pack_into("<6I", prefix, 0x12E + 24 * idx, h, off, stored, size, name_off, hdr)

    struct.pack_into("<I", prefix, 16, first_off + len(body))
    struct.pack_into("<I", prefix, 20, first_off + total_size)

    archive_bytes = bytes(prefix) + bytes(body)
    # Delta patch: write only changed chunks as <base>.ca2.bkg + <base>.ca2.XXXX
    # No full .ca2 is written, so runtime uses apply_delta_patch() instead of
    # mod_file() full-file replacement.
    out_dir = os.path.dirname(os.path.abspath(out_path))
    base_name = os.path.splitext(os.path.basename(out_path))[0]
    changed = build_ca2_delta(args.archive, archive_bytes, out_dir, base_name)
    print(f"Delta patch: {len(changed)} changed chunk(s) -> {out_dir}")
    if not args.out:
        mod_dir = os.path.join("mods", args.name)
        readme_path = os.path.join(mod_dir, "README.md")
        with open(readme_path, "w", encoding="utf-8") as rf:
            rf.write(
                f"# {args.name}\n\n"
                f"Relaxed championship/event restrictions for Redline Recompiled (`Mega.ca2`).\n\n"
                f"- **Preset:** `{args.preset}`\n"
                f"- **Modified series:** {modified}\n"
                f"- **Toggle in-game:** Main Menu -> Recomp Settings -> MODS (`{args.name}: ON/OFF`)\n"
                f"- **Rebuild:** `python tools/eventmod.py build --name {args.name} --preset {args.preset}`\n"
            )
    print(f"modified {modified} series -> delta patch in {out_dir}")


def main():
    ap = argparse.ArgumentParser(description="Build a relaxed-restrictions Mega.ca2 mod")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="list series and their restrictions")
    p_list.add_argument("--archive", default=os.path.join("game", "media", "cabs", "Mega.ca2"))
    p_list.set_defaults(func=cmd_list)

    p_build = sub.add_parser("build", help="build a modified Mega.ca2")
    p_build.add_argument("--preset", default="relaxed", help="comma-separated: none,relaxed,open,classup,stocksub,nostock,nomodel")
    p_build.add_argument("--rules", help="path to per-series rules file")
    p_build.add_argument("--name", default="RelaxedEventRestrictions", help="mod folder name under mods/")
    p_build.add_argument("--archive", default=os.path.join("game", "media", "cabs", "Mega.ca2"))
    p_build.add_argument("--out", help="override output Mega.ca2 path")
    p_build.set_defaults(func=cmd_build)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
