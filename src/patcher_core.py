"""Core installer, uninstaller, language switcher, and AGS asset patcher for The Cat Lady."""

from __future__ import annotations

import json
import os
import re
import shutil
import struct
import sys
import tempfile
from typing import Callable

import numpy as np
from PIL import Image

ProgressCB = Callable[[int, str], None]

CLIB_FOOTER_SIG = b"CLIB\x01\x02\x03\x04SIGE"
GAME_ID_BYTES = struct.pack("<I", 5796310)
ROOM_TARGETS = ("room44.crm", "room128.crm", "room140.crm", "room156.crm")
BACKUP_DIR_NAME = "_viethoa_backup"
DISABLED_FONTS_DIR = "_vi_fonts_disabled"

# Overridable for isolated self-testing
_USER_CFG_PATH_OVERRIDE: str | None = None


def get_base_dir() -> str:
    """Return directory containing payload/ (PyInstaller _MEIPASS or repo root)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return meipass
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_payload_dir() -> str:
    return os.path.join(get_base_dir(), "payload")


def get_user_cfg_path() -> str:
    if _USER_CFG_PATH_OVERRIDE is not None:
        return _USER_CFG_PATH_OVERRIDE
    return os.path.join(os.path.expanduser("~"), "Saved Games", "The Cat Lady", "acsetup.cfg")


def read_clib_table(exe_path: str) -> tuple[int, dict[str, tuple[int, int]]]:
    """Parse CLIB v21 archive table inside TheCatLady.exe dynamically by filename."""
    with open(exe_path, "rb") as f:
        f.seek(0, 2)
        fsize = f.tell()
        if fsize < 32:
            raise ValueError("File quá nhỏ, không phải TheCatLady.exe hợp lệ.")
        f.seek(-16, 2)
        tail = f.read(16)
        if tail[4:] != CLIB_FOOTER_SIG:
            raise ValueError("Không tìm thấy chữ ký CLIB trong TheCatLady.exe.")
        clib_off = struct.unpack("<I", tail[:4])[0]
        if clib_off >= fsize - 16:
            raise ValueError("Offset CLIB không hợp lệ.")
        f.seek(clib_off)
        sig = f.read(5)
        if sig != b"CLIB\x1a":
            raise ValueError(f"Header CLIB không đúng: {sig!r}")
        ver = f.read(1)[0]
        if ver != 21:
            raise ValueError(f"Phiên bản CLIB không được hỗ trợ: {ver} (cần v21 / AGS 3.4.1).")
        _ = f.read(1)  # datafile count / flags byte before seed
        seed = struct.unpack("<i", f.read(4))[0]
        state = (seed + 9338638) & 0xFFFFFFFF

        def next_byte() -> int:
            nonlocal state
            state = (state * 214013 + 2531011) & 0xFFFFFFFF
            return ((state >> 16) & 0x7FFF) & 0xFF

        def dec_bytes(d: bytes) -> bytes:
            return bytes((b - next_byte()) & 0xFF for b in d)

        def dec_int() -> int:
            return struct.unpack("<i", dec_bytes(f.read(4)))[0]

        def dec_str() -> str:
            out = bytearray()
            for _ in range(260):
                b = (f.read(1)[0] - next_byte()) & 0xFF
                if b == 0:
                    break
                out.append(b)
            return out.decode("latin1")

        num_df = dec_int()
        _ = [dec_str() for _ in range(num_df)]
        num_files = dec_int()
        names = [dec_str() for _ in range(num_files)]
        offsets = [dec_int() for _ in range(num_files)]
        sizes = [dec_int() for _ in range(num_files)]
        _ = dec_bytes(f.read(num_files))
        entries = {n: (o, s) for n, o, s in zip(names, offsets, sizes)}
        return clib_off, entries


def validate_game_dir(game_dir: str) -> tuple[bool, str]:
    """Verify game_dir contains a valid TheCatLady.exe with CLIB v21 archive."""
    if not game_dir or not os.path.isdir(game_dir):
        return False, "Thư mục không tồn tại."
    exe_path = os.path.join(game_dir, "TheCatLady.exe")
    if not os.path.isfile(exe_path):
        return False, "Không tìm thấy TheCatLady.exe trong thư mục này."
    try:
        _, entries = read_clib_table(exe_path)
        if "acsprset.spr" not in entries or "sprindex.dat" not in entries:
            return False, "TheCatLady.exe thiếu dữ liệu sprite AGS."
        return True, f"Hợp lệ (AGS CLIB v21, {len(entries)} tệp nội bộ)"
    except Exception as exc:
        return False, f"File game không hợp lệ: {exc}"


def detect_game_dirs() -> list[str]:
    """Return likely The Cat Lady installation folders found on this PC."""
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(os.path.dirname(os.path.abspath(sys.executable)))
    candidates.extend([
        os.getcwd(),
        r"D:\The Cat Lady",
        r"C:\The Cat Lady",
        r"C:\GOG Games\The Cat Lady",
        r"D:\GOG Games\The Cat Lady",
        r"C:\Program Files (x86)\GOG Galaxy\Games\The Cat Lady",
        r"C:\Program Files (x86)\Steam\steamapps\common\The Cat Lady",
        r"D:\Program Files (x86)\Steam\steamapps\common\The Cat Lady",
        r"D:\SteamLibrary\steamapps\common\The Cat Lady",
        r"E:\SteamLibrary\steamapps\common\The Cat Lady",
    ])
    found: list[str] = []
    seen: set[str] = set()
    for p in candidates:
        norm = os.path.normcase(os.path.abspath(p))
        if norm in seen:
            continue
        seen.add(norm)
        ok, _ = validate_game_dir(p)
        if ok:
            found.append(os.path.abspath(p))
    return found


def _read_cfg_key(cfg_path: str, section: str, key: str) -> str | None:
    if not os.path.isfile(cfg_path):
        return None
    sec_hdr = f"[{section.lower()}]"
    key_low = key.lower()
    in_sec = False
    with open(cfg_path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("[") and line.endswith("]"):
                in_sec = line.lower() == sec_hdr
            elif in_sec and "=" in line:
                k, v = line.split("=", 1)
                if k.strip().lower() == key_low:
                    return v.strip()
    return ""


def _read_cfg_translation(cfg_path: str) -> str | None:
    return _read_cfg_key(cfg_path, "language", "translation")


def _write_cfg_key(cfg_path: str, section: str, key: str, value: str) -> None:
    os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
    if not os.path.isfile(cfg_path):
        with open(cfg_path, "w", encoding="utf-8") as f:
            f.write(f"[{section}]\n{key}={value}\n")
        return

    with open(cfg_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()

    sec_hdr = f"[{section.lower()}]"
    key_low = key.lower()
    out: list[str] = []
    in_sec = False
    found_sec = False
    wrote_key = False
    for line in lines:
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            if in_sec and not wrote_key:
                out.append(f"{key}={value}")
                wrote_key = True
            in_sec = s.lower() == sec_hdr
            if in_sec:
                found_sec = True
            out.append(line)
        elif in_sec and "=" in s and s.split("=", 1)[0].strip().lower() == key_low:
            out.append(f"{key}={value}")
            wrote_key = True
        else:
            out.append(line)

    if not found_sec:
        out.append(f"[{section}]")
        out.append(f"{key}={value}")
    elif in_sec and not wrote_key:
        out.append(f"{key}={value}")

    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def _write_cfg_translation(cfg_path: str, lang_name: str) -> None:
    _write_cfg_key(cfg_path, "language", "translation", lang_name)


def _backup_cfgs(game_dir: str) -> None:
    bdir = os.path.join(game_dir, BACKUP_DIR_NAME)
    os.makedirs(bdir, exist_ok=True)
    gcfg = os.path.join(game_dir, "acsetup.cfg")
    gbak = os.path.join(bdir, "game_acsetup.cfg")
    if os.path.isfile(gcfg) and not os.path.isfile(gbak):
        shutil.copy2(gcfg, gbak)

    ucfg = get_user_cfg_path()
    ubak = os.path.join(bdir, "user_acsetup.cfg")
    if os.path.isfile(ucfg) and not os.path.isfile(ubak):
        shutil.copy2(ucfg, ubak)


def set_translation_cfg(game_dir: str, lang_name: str) -> None:
    """Update [language] translation= in both game and Saved Games acsetup.cfg."""
    _backup_cfgs(game_dir)
    _write_cfg_translation(os.path.join(game_dir, "acsetup.cfg"), lang_name)
    _write_cfg_translation(get_user_cfg_path(), lang_name)


def set_graphics_driver_cfg(game_dir: str, driver: str = "OGL") -> None:
    """Update [graphics] driver= in both game and Saved Games acsetup.cfg."""
    _backup_cfgs(game_dir)
    _write_cfg_key(os.path.join(game_dir, "acsetup.cfg"), "graphics", "driver", driver)
    _write_cfg_key(get_user_cfg_path(), "graphics", "driver", driver)


def list_available_languages(game_dir: str) -> list[str]:
    """Return available translation names ('' for English, plus .tra stems)."""
    langs = [""]
    if os.path.isdir(game_dir):
        tras = sorted(
            os.path.splitext(fn)[0]
            for fn in os.listdir(game_dir)
            if fn.lower().endswith(".tra")
        )
        # Put Vietnamese first after English if installed
        if "Vietnamese" in tras:
            tras.remove("Vietnamese")
            langs.append("Vietnamese")
        langs.extend(tras)
    return langs


def get_install_status(game_dir: str) -> dict:
    has_tra = os.path.isfile(os.path.join(game_dir, "Vietnamese.tra"))
    has_fonts = all(os.path.isfile(os.path.join(game_dir, f"agsfnt{i}.ttf")) for i in range(14))
    has_disabled_fonts = os.path.isdir(os.path.join(game_dir, DISABLED_FONTS_DIR))
    has_graphics = (
        os.path.isfile(os.path.join(game_dir, "acsprset.spr"))
        and os.path.isfile(os.path.join(game_dir, "sprindex.dat"))
    )
    has_ingame_menu = os.path.isfile(os.path.join(game_dir, "game28.dta"))
    user_lang = _read_cfg_translation(get_user_cfg_path())
    game_lang = _read_cfg_translation(os.path.join(game_dir, "acsetup.cfg"))
    active_lang = user_lang if user_lang is not None else (game_lang or "")
    return {
        "has_tra": has_tra,
        "has_fonts": has_fonts,
        "has_disabled_fonts": has_disabled_fonts,
        "has_graphics": has_graphics,
        "has_ingame_menu": has_ingame_menu,
        "active_lang": active_lang,
        "languages": list_available_languages(game_dir),
    }


def _rle_encode(raw: bytes, coldep: int, w: int, h: int) -> bytes:
    """AGS v6 scanline-bounded PackBits RLE encoder (max_rep=127, max_lit=127)."""
    row_bytes = w * coldep
    if len(raw) != row_bytes * h:
        raise ValueError(f"Expected {row_bytes * h} bytes for {w}x{h}x{coldep}, got {len(raw)}")
    out = bytearray()
    for y in range(h):
        row = raw[y * row_bytes : (y + 1) * row_bytes]
        i = 0
        while i < w:
            p0 = row[i * coldep : (i + 1) * coldep]
            run = 1
            while i + run < w and run < 127 and row[(i + run) * coldep : (i + run + 1) * coldep] == p0:
                run += 1
            if run >= 2:
                out.append((1 - run) & 0xFF)
                out.extend(p0)
                i += run
            else:
                lit_start = i
                lit_count = 1
                i += 1
                while i < w and lit_count < 127:
                    cur = row[i * coldep : (i + 1) * coldep]
                    nxt = row[(i + 1) * coldep : (i + 2) * coldep] if i + 1 < w else None
                    if cur == nxt:
                        break
                    lit_count += 1
                    i += 1
                out.append(lit_count - 1)
                out.extend(row[lit_start * coldep : (lit_start + lit_count) * coldep])
    return bytes(out)


def _verify_rle_scanlines(comp: bytes, coldep: int, w: int, h: int) -> None:
    """Assert RLE stream never crosses a scanline boundary and keeps c in [-126, 126]."""
    pos = 0
    x = 0
    y = 0
    n = len(comp)
    while pos < n:
        c = comp[pos]
        pos += 1
        if c >= 128:
            c -= 256
        if c == -128:
            continue
        assert -126 <= c <= 126, f"Out-of-range RLE byte c={c}"
        if c >= 0:
            cnt = c + 1
            pos += cnt * coldep
        else:
            cnt = 1 - c
            pos += coldep
        assert x + cnt <= w, f"RLE crossed scanline at y={y}, x={x}, cnt={cnt}, w={w}"
        x += cnt
        if x == w:
            x = 0
            y += 1
    assert pos == n and x == 0 and y == h, f"Scanline verification failed: {pos}/{n}, y={y}/{h}"


def _image_to_sprite_raw(img: Image.Image, target_coldep: int) -> bytes:
    rgba = np.array(img.convert("RGBA"), dtype=np.uint8)
    if target_coldep == 4:
        bgra = rgba[:, :, [2, 1, 0, 3]].copy()
        trans = rgba[:, :, 3] == 0
        bgra[trans] = [255, 0, 255, 0]
        return bgra.tobytes()
    if target_coldep == 2:
        r = (rgba[:, :, 0].astype(np.uint16) >> 3) << 11
        g = (rgba[:, :, 1].astype(np.uint16) >> 2) << 5
        b = rgba[:, :, 2].astype(np.uint16) >> 3
        rgb565 = r | g | b
        rgb565 = np.where((rgba[:, :, 3] >= 128) & (rgb565 == 0xF81F), 0xF81E, rgb565)
        rgb565 = np.where(rgba[:, :, 3] < 128, 0xF81F, rgb565).astype(np.uint16)
        return rgb565.tobytes()
    raise ValueError(f"Unsupported sprite coldep: {target_coldep}")


def _ags_lzss_decode(comp: bytes, uncomp_len: int) -> bytes:
    out = bytearray()
    ring = bytearray(4096)
    r = 0
    pos = 0
    n = len(comp)
    while pos < n and len(out) < uncomp_len:
        fl = comp[pos]
        pos += 1
        for bit in range(8):
            if len(out) >= uncomp_len or pos >= n:
                break
            if (fl & (1 << bit)) == 0:
                b = comp[pos]
                pos += 1
                out.append(b)
                ring[r] = b
                r = (r + 1) & 0xFFF
            else:
                b0 = comp[pos]
                b1 = comp[pos + 1]
                pos += 2
                dist = (b0 | ((b1 & 0x0F) << 8)) + 1
                ln = (b1 >> 4) + 3
                off = (r - dist) & 0xFFF
                for k in range(ln):
                    c = ring[(off + k) & 0xFFF]
                    out.append(c)
                    ring[r] = c
                    r = (r + 1) & 0xFFF
    return bytes(out)


def _ags_lzss_encode(raw: bytes) -> bytes:
    out = bytearray()
    n = len(raw)
    head: dict[bytes, int] = {}
    pos = 0
    while pos < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if pos >= n:
                break
            best_len = 0
            best_dist = 0
            if pos + 3 <= n:
                key = raw[pos : pos + 3]
                prev = head.get(key)
                if prev is not None:
                    dist = pos - prev
                    if 1 <= dist <= 4096:
                        max_l = min(18, n - pos)
                        ln = 3
                        while ln < max_l and raw[prev + ln] == raw[pos + ln]:
                            ln += 1
                        best_len = ln
                        best_dist = dist
                head[key] = pos

            if best_len >= 3:
                flags |= 1 << bit
                d_enc = best_dist - 1
                out.append(d_enc & 0xFF)
                out.append(((best_len - 3) << 4) | ((d_enc >> 8) & 0x0F))
                for k in range(1, best_len):
                    if pos + k + 3 <= n:
                        head[raw[pos + k : pos + k + 3]] = pos + k
                pos += best_len
            else:
                out.append(raw[pos])
                pos += 1
        out[flag_pos] = flags
    return bytes(out)


def _find_bg_offset(b1: bytes) -> tuple[int, int, int, int, int]:
    idx = 0
    while True:
        gpos = b1.find(GAME_ID_BYTES, idx)
        if gpos == -1:
            break
        idx = gpos + 1
        p = gpos + 1158
        if p + 8 <= len(b1):
            ulen, clen = struct.unpack("<II", b1[p : p + 8])
            if 1000 <= ulen <= 40000000 and 100 <= clen <= len(b1) - p - 8:
                dec8 = _ags_lzss_decode(b1[p + 8 : p + 8 + min(clen, 32)], 8)
                if len(dec8) >= 8:
                    pitch, hh = struct.unpack("<II", dec8[:8])
                    if pitch * hh == ulen - 8:
                        return p, ulen, clen, pitch, hh
    raise RuntimeError("Không tìm thấy nền LZSS trong file .crm")


def _patch_sprites_from_exe(
    exe_path: str,
    clib_off: int,
    entries: dict[str, tuple[int, int]],
    graphics_dir: str,
    out_dir: str,
    progress_cb: ProgressCB | None = None,
) -> int:
    sidx_off, sidx_size = entries["sprindex.dat"]
    spr_off, _ = entries["acsprset.spr"]
    spr_base = clib_off + spr_off

    edits: dict[int, str] = {}
    for fn in os.listdir(graphics_dir):
        m = re.match(r"^spr_(\d+)\.png$", fn, re.IGNORECASE)
        if m:
            edits[int(m.group(1))] = os.path.join(graphics_dir, fn)

    with open(exe_path, "rb") as f:
        f.seek(clib_off + sidx_off)
        sidx = f.read(sidx_size)
    assert sidx[:8] == b"SPRINDEX"
    idx_ver, sid, top, count = struct.unpack("<iiii", sidx[8:24])
    p = 24
    widths = list(struct.unpack(f"<{count}h", sidx[p : p + count * 2]))
    p += count * 2
    heights = list(struct.unpack(f"<{count}h", sidx[p : p + count * 2]))
    p += count * 2
    offsets = list(struct.unpack(f"<{count}i", sidx[p : p + count * 4]))

    new_widths = list(widths)
    new_heights = list(heights)
    new_offsets = [0] * count

    spr_tmp = os.path.join(out_dir, "acsprset.spr.tmp")
    idx_tmp = os.path.join(out_dir, "sprindex.dat.tmp")
    spr_dst = os.path.join(out_dir, "acsprset.spr")
    idx_dst = os.path.join(out_dir, "sprindex.dat")

    try:
        with open(exe_path, "rb") as fin, open(spr_tmp, "wb") as fout:
            fin.seek(spr_base)
            fout.write(fin.read(22))

            for i in range(count):
                if progress_cb and i % 400 == 0:
                    pct = 20 + int(55 * i / count)
                    progress_cb(pct, f"Đang đóng gói sprite Việt hóa ({i}/{count})...")
                off = offsets[i]
                if off <= 0:
                    new_offsets[i] = 0
                    continue
                new_offsets[i] = fout.tell()
                fin.seek(spr_base + off)
                coldep, w, h, dlen = struct.unpack("<hhhi", fin.read(10))

                if i in edits:
                    img = Image.open(edits[i])
                    if img.size != (w, h):
                        raise ValueError(
                            f"Kích thước sprite #{i} không khớp ({img.size} != {(w, h)})."
                        )
                    target_cd = coldep if coldep in (2, 4) else 4
                    raw = _image_to_sprite_raw(img, target_cd)
                    comp = _rle_encode(raw, target_cd, w, h)
                    fout.write(struct.pack("<hhhi", target_cd, w, h, len(comp)))
                    fout.write(comp)
                    new_widths[i] = w
                    new_heights[i] = h
                else:
                    fout.write(struct.pack("<hhhi", coldep, w, h, dlen))
                    fout.write(fin.read(dlen))

        with open(idx_tmp, "wb") as fidx:
            fidx.write(b"SPRINDEX")
            fidx.write(struct.pack("<iiii", idx_ver, sid, top, count))
            fidx.write(struct.pack(f"<{count}h", *new_widths))
            fidx.write(struct.pack(f"<{count}h", *new_heights))
            fidx.write(struct.pack(f"<{count}i", *new_offsets))

        os.replace(spr_tmp, spr_dst)
        os.replace(idx_tmp, idx_dst)
    except Exception:
        for tmp in (spr_tmp, idx_tmp):
            if os.path.exists(tmp):
                os.remove(tmp)
        raise

    return len(edits)


def _patch_rooms_from_exe(
    exe_path: str,
    clib_off: int,
    entries: dict[str, tuple[int, int]],
    graphics_dir: str,
    out_dir: str,
    progress_cb: ProgressCB | None = None,
) -> int:
    patched = 0
    for idx, rname in enumerate(ROOM_TARGETS):
        png_path = os.path.join(graphics_dir, f"{rname}.png")
        if not os.path.isfile(png_path) or rname not in entries:
            continue
        if progress_cb:
            progress_cb(78 + idx * 5, f"Đang cập nhật biển báo màn {rname}...")
        ro, rs = entries[rname]
        with open(exe_path, "rb") as f:
            f.seek(clib_off + ro)
            room_bytes = f.read(rs)
        blen = struct.unpack("<I", room_bytes[3:7])[0]
        b1 = room_bytes[7 : 7 + blen]
        p, ulen, clen, pitch, hh = _find_bg_offset(b1)
        rbpp = struct.unpack("<i", b1[:4])[0]
        bpp = rbpp if rbpp in (2, 4) else 2
        w = pitch // bpp

        img = Image.open(png_path).convert("RGB")
        if img.size != (w, hh):
            raise ValueError(f"Kích thước {rname} không khớp ({img.size} != {(w, hh)}).")
        rgb = np.array(img, dtype=np.uint8)
        if bpp == 2:
            r = (rgb[:, :, 0].astype(np.uint16) >> 3) << 11
            g = (rgb[:, :, 1].astype(np.uint16) >> 2) << 5
            b = rgb[:, :, 2].astype(np.uint16) >> 3
            px_bytes = (r | g | b).tobytes()
        else:
            bgra = np.empty((hh, w, 4), dtype=np.uint8)
            bgra[:, :, 0] = rgb[:, :, 2]
            bgra[:, :, 1] = rgb[:, :, 1]
            bgra[:, :, 2] = rgb[:, :, 0]
            bgra[:, :, 3] = 255
            px_bytes = bgra.tobytes()

        raw = struct.pack("<II", pitch, hh) + px_bytes
        comp = _ags_lzss_encode(raw)
        if _ags_lzss_decode(comp, ulen) != raw:
            raise RuntimeError(f"Lỗi kiểm tra nén LZSS trên {rname}.")

        new_b1 = b1[:p] + struct.pack("<II", ulen, len(comp)) + comp + b1[p + 8 + clen :]
        new_room = (
            room_bytes[:2]
            + struct.pack("<BI", 1, len(new_b1))
            + new_b1
            + room_bytes[7 + blen :]
        )
        tmp_p = os.path.join(out_dir, f"{rname}.tmp")
        dst_p = os.path.join(out_dir, rname)
        with open(tmp_p, "wb") as fout:
            fout.write(new_room)
        os.replace(tmp_p, dst_p)
        patched += 1
    return patched


def _patch_game28_from_exe(
    exe_path: str,
    clib_off: int,
    entries: dict[str, tuple[int, int]],
    out_dir: str,
) -> bool:
    """Create loose game28.dta replacing Portuguese slot with Vietnamese (0-byte size delta)."""
    if "game28.dta" not in entries:
        raise ValueError("Không tìm thấy game28.dta trong TheCatLady.exe.")
    go, gs = entries["game28.dta"]
    with open(exe_path, "rb") as f:
        f.seek(clib_off + go)
        data = f.read(gs)

    old_lang = b"Portuguese\x00"
    new_lang = b"Vietnamese\x00"
    old_btn = b"LANGUAGE: PORTUGU\xcaS\x00"
    new_btn = b"LANGUAGE: VIETNAMESE\x00"

    if data.count(old_lang) != 1:
        raise ValueError(f"Unexpected count for Portuguese\\0 in game28.dta: {data.count(old_lang)}")
    if data.count(old_btn) != 1:
        raise ValueError(f"Unexpected count for LANGUAGE: PORTUGUÊS\\0 in game28.dta: {data.count(old_btn)}")

    btn_pos = data.index(old_btn)
    # GUI button text field is 50 bytes null-padded; verify padding covers new_btn (21 bytes)
    if data[btn_pos : btn_pos + len(new_btn)] != old_btn + b"\x00" * (len(new_btn) - len(old_btn)):
        raise ValueError("Không đủ vùng đệm null sau LANGUAGE: PORTUGUÊS trong game28.dta.")

    patched = bytearray(data)
    lang_pos = data.index(old_lang)
    patched[lang_pos : lang_pos + len(new_lang)] = new_lang
    patched[btn_pos : btn_pos + len(new_btn)] = new_btn
    assert len(patched) == len(data)

    tmp_p = os.path.join(out_dir, "game28.dta.tmp")
    dst_p = os.path.join(out_dir, "game28.dta")
    with open(tmp_p, "wb") as fout:
        fout.write(patched)
    os.replace(tmp_p, dst_p)
    return True


def _deploy_fonts(game_dir: str) -> None:
    payload_fonts = os.path.join(get_payload_dir(), "fonts")
    with open(os.path.join(payload_fonts, "font_map.json"), "r", encoding="utf-8-sig") as f:
        fmap = json.load(f)
    for slot_str, fname in fmap.items():
        src = os.path.join(payload_fonts, fname)
        dst = os.path.join(game_dir, f"agsfnt{int(slot_str)}.ttf")
        shutil.copy2(src, dst)
    dis_dir = os.path.join(game_dir, DISABLED_FONTS_DIR)
    if os.path.isdir(dis_dir):
        shutil.rmtree(dis_dir, ignore_errors=True)


def install_viethoa(
    game_dir: str,
    include_graphics: bool = True,
    fix_alttab: bool = True,
    progress_cb: ProgressCB | None = None,
) -> str:
    """Install Vietnamese translation, fonts, and optional graphics into game_dir."""
    ok, msg = validate_game_dir(game_dir)
    if not ok:
        raise ValueError(msg)

    payload = get_payload_dir()
    if progress_cb:
        progress_cb(5, "Đang sao lưu cấu hình acsetup.cfg...")
    _backup_cfgs(game_dir)

    if progress_cb:
        progress_cb(10, "Đang cài đặt tệp ngôn ngữ Vietnamese.tra...")
    shutil.copy2(
        os.path.join(payload, "Vietnamese.tra"),
        os.path.join(game_dir, "Vietnamese.tra"),
    )

    if progress_cb:
        progress_cb(15, "Đang cài đặt 14 font tiếng Việt...")
    _deploy_fonts(game_dir)

    exe_path = os.path.join(game_dir, "TheCatLady.exe")
    clib_off, entries = read_clib_table(exe_path)

    if progress_cb:
        progress_cb(18, "Đang thêm Tiếng Việt vào menu Tùy chọn trong game (game28.dta)...")
    _patch_game28_from_exe(exe_path, clib_off, entries, game_dir)

    spr_cnt = 0
    rm_cnt = 0
    if include_graphics:
        gdir = os.path.join(payload, "graphics")
        spr_cnt = _patch_sprites_from_exe(exe_path, clib_off, entries, gdir, game_dir, progress_cb)
        rm_cnt = _patch_rooms_from_exe(exe_path, clib_off, entries, gdir, game_dir, progress_cb)
    else:
        # Remove loose graphics if user opted out on reinstall
        for fn in ("acsprset.spr", "sprindex.dat", *ROOM_TARGETS):
            p = os.path.join(game_dir, fn)
            if os.path.isfile(p):
                os.remove(p)

    if progress_cb:
        progress_cb(96, "Đang kích hoạt ngôn ngữ Tiếng Việt trong cấu hình...")
    set_translation_cfg(game_dir, "Vietnamese")
    if fix_alttab:
        set_graphics_driver_cfg(game_dir, "OGL")

    if progress_cb:
        progress_cb(100, "Hoàn tất cài đặt Việt hóa!")

    if include_graphics:
        return f"Đã cài xong: 7.048 dòng thoại + 14 font + {spr_cnt} sprite & {rm_cnt} màn chơi."
    return "Đã cài xong: 7.048 dòng thoại + 14 font tiếng Việt (không kèm đồ họa)."


def switch_language(game_dir: str, lang_name: str) -> str:
    """Switch active game language safely (toggling Vietnamese fonts cleanly)."""
    ok, msg = validate_game_dir(game_dir)
    if not ok:
        raise ValueError(msg)

    dis_dir = os.path.join(game_dir, DISABLED_FONTS_DIR)
    if lang_name == "Vietnamese":
        if not os.path.isfile(os.path.join(game_dir, "Vietnamese.tra")):
            shutil.copy2(
                os.path.join(get_payload_dir(), "Vietnamese.tra"),
                os.path.join(game_dir, "Vietnamese.tra"),
            )
        if os.path.isdir(dis_dir):
            for i in range(14):
                src = os.path.join(dis_dir, f"agsfnt{i}.ttf")
                if os.path.isfile(src):
                    shutil.move(src, os.path.join(game_dir, f"agsfnt{i}.ttf"))
            shutil.rmtree(dis_dir, ignore_errors=True)
        else:
            _deploy_fonts(game_dir)
        set_translation_cfg(game_dir, "Vietnamese")
        return "Đã chuyển sang Tiếng Việt (đã bật lại 14 font tiếng Việt)."

    # Switching to English ("") or another language (.tra): park Vietnamese fonts so original fonts load
    os.makedirs(dis_dir, exist_ok=True)
    for i in range(14):
        src = os.path.join(game_dir, f"agsfnt{i}.ttf")
        if os.path.isfile(src):
            shutil.move(src, os.path.join(dis_dir, f"agsfnt{i}.ttf"))
    set_translation_cfg(game_dir, lang_name)
    label = "English (Gốc)" if not lang_name else lang_name
    return f"Đã chuyển ngôn ngữ sang: {label}."


def uninstall_viethoa(game_dir: str, progress_cb: ProgressCB | None = None) -> str:
    """Remove all Vietnamese localization loose files and restore original acsetup.cfg."""
    if not os.path.isdir(game_dir):
        raise ValueError("Thư mục game không tồn tại.")

    targets = (
        ["Vietnamese.tra", "game28.dta", "acsprset.spr", "sprindex.dat"]
        + [f"agsfnt{i}.ttf" for i in range(14)]
        + list(ROOM_TARGETS)
    )
    removed = 0
    for idx, fn in enumerate(targets):
        p = os.path.join(game_dir, fn)
        if os.path.isfile(p):
            os.remove(p)
            removed += 1
        if progress_cb:
            progress_cb(int(80 * (idx + 1) / len(targets)), f"Đang dọn dẹp {fn}...")

    dis_dir = os.path.join(game_dir, DISABLED_FONTS_DIR)
    if os.path.isdir(dis_dir):
        shutil.rmtree(dis_dir, ignore_errors=True)

    bdir = os.path.join(game_dir, BACKUP_DIR_NAME)
    gbak = os.path.join(bdir, "game_acsetup.cfg")
    ubak = os.path.join(bdir, "user_acsetup.cfg")
    if os.path.isfile(gbak):
        shutil.copy2(gbak, os.path.join(game_dir, "acsetup.cfg"))
    elif os.path.isfile(os.path.join(game_dir, "acsetup.cfg")):
        _write_cfg_translation(os.path.join(game_dir, "acsetup.cfg"), "")

    ucfg = get_user_cfg_path()
    if os.path.isfile(ubak):
        os.makedirs(os.path.dirname(ucfg), exist_ok=True)
        shutil.copy2(ubak, ucfg)
    elif os.path.isfile(ucfg):
        _write_cfg_translation(ucfg, "")

    if os.path.isdir(bdir):
        shutil.rmtree(bdir, ignore_errors=True)

    if progress_cb:
        progress_cb(100, "Đã gỡ Việt hóa và khôi phục nguyên bản!")
    return f"Đã gỡ bỏ {removed} tệp Việt hóa và khôi phục cấu hình gốc."


def _self_test() -> None:
    global _USER_CFG_PATH_OVERRIDE
    real_dir = r"d:\The Cat Lady"
    ok, msg = validate_game_dir(real_dir)
    assert ok, f"Real game check failed: {msg}"

    # Verify all payload files exist & match dimensions in real CLIB
    clib_off, entries = read_clib_table(os.path.join(real_dir, "TheCatLady.exe"))
    for key in ("acsprset.spr", "sprindex.dat", *ROOM_TARGETS):
        assert key in entries, f"Missing CLIB key: {key}"

    gdir = os.path.join(get_payload_dir(), "graphics")
    assert os.path.isfile(os.path.join(get_payload_dir(), "Vietnamese.tra"))

    with tempfile.TemporaryDirectory(dir=get_base_dir()) as tmp:
        _USER_CFG_PATH_OVERRIDE = os.path.join(tmp, "saved_acsetup.cfg")
        with open(os.path.join(tmp, "acsetup.cfg"), "w", encoding="utf-8") as f:
            f.write("[graphics]\ndriver=D3D9\nwindowed=0\n[language]\ntranslation=\n")
        # Create hardlink to TheCatLady.exe on same NTFS drive (0 bytes copied!)
        os.link(os.path.join(real_dir, "TheCatLady.exe"), os.path.join(tmp, "TheCatLady.exe"))

        res1 = install_viethoa(tmp, include_graphics=False, fix_alttab=True)
        assert os.path.isfile(os.path.join(tmp, "Vietnamese.tra"))
        assert os.path.isfile(os.path.join(tmp, "agsfnt13.ttf"))
        g28_path = os.path.join(tmp, "game28.dta")
        assert os.path.isfile(g28_path)
        with open(g28_path, "rb") as gf:
            gd = gf.read()
        assert len(gd) == entries["game28.dta"][1]
        assert b"Vietnamese\x00" in gd and b"LANGUAGE: VIETNAMESE\x00" in gd
        assert _read_cfg_translation(_USER_CFG_PATH_OVERRIDE) == "Vietnamese"
        assert _read_cfg_key(_USER_CFG_PATH_OVERRIDE, "graphics", "driver") == "OGL"
        assert _read_cfg_key(os.path.join(tmp, "acsetup.cfg"), "graphics", "driver") == "OGL"

        switch_language(tmp, "")
        assert not os.path.isfile(os.path.join(tmp, "agsfnt0.ttf"))
        assert os.path.isdir(os.path.join(tmp, DISABLED_FONTS_DIR))
        assert _read_cfg_translation(_USER_CFG_PATH_OVERRIDE) == ""

        switch_language(tmp, "Vietnamese")
        assert os.path.isfile(os.path.join(tmp, "agsfnt0.ttf"))
        assert _read_cfg_translation(_USER_CFG_PATH_OVERRIDE) == "Vietnamese"

        res2 = uninstall_viethoa(tmp)
        assert not os.path.isfile(os.path.join(tmp, "Vietnamese.tra"))
        assert not os.path.isfile(os.path.join(tmp, "game28.dta"))
        assert not os.path.isfile(os.path.join(tmp, "agsfnt0.ttf"))
        assert _read_cfg_translation(os.path.join(tmp, "acsetup.cfg")) == ""
        assert _read_cfg_key(os.path.join(tmp, "acsetup.cfg"), "graphics", "driver") == "D3D9"

        # Verify sprite & room payload PNG dimensions match CLIB
        sidx_off, sidx_size = entries["sprindex.dat"]
        with open(os.path.join(real_dir, "TheCatLady.exe"), "rb") as f:
            f.seek(clib_off + sidx_off)
            sidx = f.read(sidx_size)
        count = struct.unpack("<i", sidx[20:24])[0]
        widths = struct.unpack(f"<{count}h", sidx[24 : 24 + count * 2])
        heights = struct.unpack(f"<{count}h", sidx[24 + count * 2 : 24 + count * 4])
        spr_checked = 0
        for fn in os.listdir(gdir):
            m = re.match(r"^spr_(\d+)\.png$", fn)
            if m:
                sid = int(m.group(1))
                im = Image.open(os.path.join(gdir, fn))
                assert im.size == (widths[sid], heights[sid]), f"Size mismatch on #{sid}"
                spr_checked += 1

        # Verify scanline-bounded RLE encoding on sprite #2517
        test_im = Image.open(os.path.join(gdir, "spr_2517.png"))
        raw_2517 = _image_to_sprite_raw(test_im, 4)
        comp_2517 = _rle_encode(raw_2517, 4, test_im.size[0], test_im.size[1])
        _verify_rle_scanlines(comp_2517, 4, test_im.size[0], test_im.size[1])

        # Also test LZSS round-trip via _patch_rooms_from_exe into tmp
        rm_cnt = _patch_rooms_from_exe(
            os.path.join(tmp, "TheCatLady.exe"), clib_off, entries, gdir, tmp
        )
        assert rm_cnt == 4
        os.unlink(os.path.join(tmp, "TheCatLady.exe"))
        _USER_CFG_PATH_OVERRIDE = None

    print(
        f"patcher_core --self-test OK: {res1} | {res2} | "
        f"verified {spr_checked} sprite sizes + {rm_cnt} room patches."
    )


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        _self_test()
