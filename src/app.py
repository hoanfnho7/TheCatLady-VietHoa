"""Windows GUI installer, uninstaller, and language switcher for The Cat Lady Vietnamese patch."""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patcher_core as core

APP_TITLE = "The Cat Lady - Việt Hóa Installer v1.2.0"

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


class VietHoaApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("680x580")
        self.root.minsize(640, 540)

        self.busy = False
        self.dir_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Chưa chọn thư mục game.")
        self.state_var = tk.StringVar(value="")
        self.inc_text_var = tk.BooleanVar(value=True)
        self.inc_gfx_var = tk.BooleanVar(value=True)
        self.fix_alttab_var = tk.BooleanVar(value=True)
        self.lang_var = tk.StringVar(value="Tiếng Việt")
        self.lang_choices_map: dict[str, str] = {"Tiếng Việt": "Vietnamese", "English (Gốc)": ""}

        self._build_ui()
        self._auto_detect()

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 6}
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")

        main = ttk.Frame(self.root, padding=14)
        main.pack(fill="both", expand=True)

        # Header
        hdr = ttk.Frame(main)
        hdr.pack(fill="x", pady=(0, 8))
        ttk.Label(
            hdr,
            text="THE CAT LADY — BẢN VIỆT HÓA",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            hdr,
            text="7.048 dòng thoại & giao diện • 14 font tiếng Việt • 34 ảnh logo/biển báo • Có sẵn Tiếng Việt trong Tùy chọn game",
            font=("Segoe UI", 9),
            foreground="#555555",
        ).pack(anchor="w", pady=(2, 0))

        # Game directory picker
        dir_box = ttk.LabelFrame(main, text=" 1. Đường dẫn thư mục game (chứa TheCatLady.exe) ", padding=10)
        dir_box.pack(fill="x", pady=6)

        row1 = ttk.Frame(dir_box)
        row1.pack(fill="x")
        self.dir_entry = ttk.Entry(row1, textvariable=self.dir_var, font=("Segoe UI", 9))
        self.dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.dir_var.trace_add("write", lambda *_: self._refresh_status())

        self.btn_browse = ttk.Button(row1, text="Chọn thư mục...", command=self._browse_dir)
        self.btn_browse.pack(side="right")

        self.lbl_valid = ttk.Label(dir_box, textvariable=self.status_var, font=("Segoe UI", 9, "bold"))
        self.lbl_valid.pack(anchor="w", pady=(6, 0))
        ttk.Label(dir_box, textvariable=self.state_var, font=("Segoe UI", 9), foreground="#333333").pack(
            anchor="w", pady=(2, 0)
        )

        # Options & Install/Uninstall
        opt_box = ttk.LabelFrame(main, text=" 2. Cài đặt / Gỡ bỏ ", padding=10)
        opt_box.pack(fill="x", pady=6)

        ttk.Checkbutton(
            opt_box,
            text="Việt hóa toàn bộ lời thoại, menu, giao diện & 14 font tiếng Việt (bắt buộc)",
            variable=self.inc_text_var,
            state="disabled",
        ).pack(anchor="w")
        ttk.Checkbutton(
            opt_box,
            text="Việt hóa đồ họa (Logo, Cảnh báo 18+, Sơ đồ chung cư, Biển báo - tạo file rời ~824 MB)",
            variable=self.inc_gfx_var,
        ).pack(anchor="w", pady=(4, 2))
        ttk.Checkbutton(
            opt_box,
            text="Sửa lỗi crash khi Alt+Tab / Win+Tab (chuyển đồ họa sang OpenGL)",
            variable=self.fix_alttab_var,
        ).pack(anchor="w", pady=(2, 8))

        btn_row = ttk.Frame(opt_box)
        btn_row.pack(fill="x")
        self.btn_install = ttk.Button(btn_row, text="Cài Việt Hóa", command=self._on_install)
        self.btn_install.pack(side="left", ipadx=12, ipady=4)

        self.btn_uninstall = ttk.Button(btn_row, text="Gỡ Việt Hóa (Về bản gốc)", command=self._on_uninstall)
        self.btn_uninstall.pack(side="left", padx=8, ipadx=8, ipady=4)

        self.btn_play = ttk.Button(btn_row, text="Chơi Game", command=self._on_play)
        self.btn_play.pack(side="right", ipadx=10, ipady=4)

        # Language switcher
        lang_box = ttk.LabelFrame(main, text=" 3. Đổi ngôn ngữ nhanh & Cài đặt game ", padding=10)
        lang_box.pack(fill="x", pady=6)

        lrow = ttk.Frame(lang_box)
        lrow.pack(fill="x")
        ttk.Label(lrow, text="Ngôn ngữ đang chọn:").pack(side="left", padx=(0, 8))
        self.lang_combo = ttk.Combobox(lrow, textvariable=self.lang_var, state="readonly", width=24)
        self.lang_combo.pack(side="left", padx=(0, 8))

        self.btn_apply_lang = ttk.Button(lrow, text="Áp dụng ngôn ngữ", command=self._on_switch_lang)
        self.btn_apply_lang.pack(side="left")

        self.btn_winsetup = ttk.Button(lrow, text="Mở winsetup.exe", command=self._on_winsetup)
        self.btn_winsetup.pack(side="right")

        # Progress + Log
        self.progress = ttk.Progressbar(main, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(8, 4))

        self.log_box = scrolledtext.ScrolledText(main, height=8, font=("Consolas", 9), state="disabled")
        self.log_box.pack(fill="both", expand=True, **{"pady": (2, 0)})
        self._log("Sẵn sàng. Chọn thư mục chứa TheCatLady.exe rồi bấm 'Cài Việt Hóa'.")

    def _log(self, msg: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _auto_detect(self) -> None:
        dirs = core.detect_game_dirs()
        if dirs:
            self.dir_var.set(dirs[0])
            self._log(f"Đã tự động tìm thấy game tại: {dirs[0]}")
        else:
            self._refresh_status()

    def _browse_dir(self) -> None:
        chosen = filedialog.askdirectory(title="Chọn thư mục chứa TheCatLady.exe")
        if chosen:
            self.dir_var.set(os.path.normpath(chosen))

    def _refresh_status(self) -> None:
        gdir = self.dir_var.get().strip()
        ok, msg = core.validate_game_dir(gdir)
        if not ok:
            self.status_var.set(f"✖ {msg}")
            self.lbl_valid.configure(foreground="#b00020")
            self.state_var.set("")
            self._set_action_states(valid=False)
            return

        self.status_var.set(f"✔ {msg}")
        self.lbl_valid.configure(foreground="#0a6e2a")
        st = core.get_install_status(gdir)
        parts = [
            f"Text: {'Đã cài' if st['has_tra'] else 'Chưa cài'}",
            f"Font: {'Đã bật' if st['has_fonts'] else ('Đang tạm tắt' if st['has_disabled_fonts'] else 'Gốc')}",
            f"Menu trong game: {'Có Tiếng Việt' if st['has_ingame_menu'] else 'Gốc'}",
            f"Đồ họa: {'Đã cài' if st['has_graphics'] else 'Gốc'}",
            f"Ngôn ngữ: {st['active_lang'] or 'English (Gốc)'}",
        ]
        self.state_var.set(" | ".join(parts))

        # Populate language combo
        self.lang_choices_map = {}
        display_vals = []
        for code in st["languages"]:
            label = "English (Gốc)" if code == "" else ("Tiếng Việt" if code == "Vietnamese" else code)
            self.lang_choices_map[label] = code
            display_vals.append(label)
        if "Tiếng Việt" not in self.lang_choices_map:
            self.lang_choices_map["Tiếng Việt"] = "Vietnamese"
            display_vals.insert(1, "Tiếng Việt")
        self.lang_combo["values"] = display_vals
        cur_label = "English (Gốc)" if st["active_lang"] == "" else (
            "Tiếng Việt" if st["active_lang"] == "Vietnamese" else st["active_lang"]
        )
        if cur_label in self.lang_choices_map:
            self.lang_var.set(cur_label)

        self._set_action_states(
            valid=True,
            has_any=(st["has_tra"] or st["has_fonts"] or st["has_graphics"] or st["has_ingame_menu"]),
        )

    def _set_action_states(self, valid: bool, has_any: bool = False) -> None:
        if self.busy:
            for w in (self.btn_install, self.btn_uninstall, self.btn_play, self.btn_apply_lang, self.btn_winsetup, self.btn_browse):
                w.configure(state="disabled")
            return
        self.btn_browse.configure(state="normal")
        self.btn_install.configure(state="normal" if valid else "disabled")
        self.btn_uninstall.configure(state="normal" if (valid and has_any) else "disabled")
        self.btn_play.configure(state="normal" if valid else "disabled")
        self.btn_apply_lang.configure(state="normal" if valid else "disabled")
        has_setup = valid and os.path.isfile(os.path.join(self.dir_var.get().strip(), "winsetup.exe"))
        self.btn_winsetup.configure(state="normal" if has_setup else "disabled")

    def _run_worker(self, fn) -> None:
        self.busy = True
        self._set_action_states(valid=True)
        self.progress["value"] = 0

        def progress_cb(pct: int, msg: str) -> None:
            self.root.after(0, lambda: self._on_progress(pct, msg))

        def target() -> None:
            try:
                result = fn(progress_cb)
                self.root.after(0, lambda: self._on_done(True, result))
            except Exception as exc:
                err = str(exc)
                self.root.after(0, lambda: self._on_done(False, err))

        threading.Thread(target=target, daemon=True).start()

    def _on_progress(self, pct: int, msg: str) -> None:
        self.progress["value"] = pct
        self._log(f"[{pct:3d}%] {msg}")

    def _on_done(self, ok: bool, msg: str) -> None:
        self.busy = False
        self._refresh_status()
        if ok:
            self.progress["value"] = 100
            self._log(f"✔ {msg}")
            messagebox.showinfo("Hoàn tất", msg)
        else:
            self._log(f"✖ Lỗi: {msg}")
            messagebox.showerror("Có lỗi xảy ra", msg)

    def _on_install(self) -> None:
        gdir = self.dir_var.get().strip()
        inc_gfx = self.inc_gfx_var.get()
        fix_tab = self.fix_alttab_var.get()
        self._log(
            f"Bắt đầu cài Việt hóa vào: {gdir} "
            f"(đồ họa={'Có' if inc_gfx else 'Không'}, fix Win+Tab OGL={'Có' if fix_tab else 'Không'})"
        )
        self._run_worker(
            lambda cb: core.install_viethoa(
                gdir, include_graphics=inc_gfx, fix_alttab=fix_tab, progress_cb=cb
            )
        )

    def _on_uninstall(self) -> None:
        gdir = self.dir_var.get().strip()
        if not messagebox.askyesno(
            "Xác nhận gỡ Việt hóa",
            "Gỡ toàn bộ file Việt hóa rời và đưa game về ngôn ngữ/đồ họa gốc?\n"
            "(Save game của bạn vẫn được giữ nguyên.)",
        ):
            return
        self._log(f"Đang gỡ Việt hóa tại: {gdir}")
        self._run_worker(lambda cb: core.uninstall_viethoa(gdir, progress_cb=cb))

    def _on_switch_lang(self) -> None:
        gdir = self.dir_var.get().strip()
        label = self.lang_var.get()
        code = self.lang_choices_map.get(label, "")
        try:
            msg = core.switch_language(gdir, code)
            self._log(f"✔ {msg}")
            self._refresh_status()
            messagebox.showinfo("Đổi ngôn ngữ", msg)
        except Exception as exc:
            self._log(f"✖ Lỗi đổi ngôn ngữ: {exc}")
            messagebox.showerror("Lỗi", str(exc))

    def _on_play(self) -> None:
        gdir = self.dir_var.get().strip()
        exe = os.path.join(gdir, "TheCatLady.exe")
        if os.path.isfile(exe):
            subprocess.Popen([exe], cwd=gdir)

    def _on_winsetup(self) -> None:
        gdir = self.dir_var.get().strip()
        exe = os.path.join(gdir, "winsetup.exe")
        if os.path.isfile(exe):
            subprocess.Popen([exe], cwd=gdir)


def main() -> None:
    root = tk.Tk()
    VietHoaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
