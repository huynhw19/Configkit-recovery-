"""
ConfigKit Recovery — VIP Read-Only Scanner
-----------------------------------------
A Windows desktop app with Quick, Full, and Custom scan modes.

Safety:
- This scanner is read-only.
- It reads directory entries and file metadata only.
- It does not open file contents or modify, move, delete, quarantine,
  repair, back up, or restore anything.
- Symbolic links and junction-like reparse points are not followed.

Requirements: Python 3.10+ with Tkinter (included with most Windows Python installs).
Run: python configkit_recovery.py
"""

from __future__ import annotations

import os
import queue
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


APP_TITLE = "ConfigKit Recovery"
BG = "#0b1020"
PANEL = "#151d33"
PANEL_ALT = "#1b2742"
GOLD = "#f4c95d"
GOLD_BRIGHT = "#ffe39a"
TEXT = "#f4f6fb"
MUTED = "#aab4ca"
PURPLE = "#9b8cff"
GREEN = "#6fe0ad"
RED = "#ff8585"

LARGE_FILE_BYTES = 500 * 1024 * 1024
RECENT_DAYS = 7


@dataclass
class ScanResult:
    files: int = 0
    folders: int = 0
    bytes_seen: int = 0
    large_files: int = 0
    recent_files: int = 0
    inaccessible: int = 0
    skipped_links: int = 0
    started: float = 0.0
    finished: float = 0.0
    cancelled: bool = False


class Scanner:
    """Metadata-only scanner. Never opens file contents."""

    def __init__(self, event_queue: queue.Queue, cancel_event: threading.Event):
        self.events = event_queue
        self.cancel = cancel_event

    def emit(self, kind: str, **data):
        self.events.put((kind, data))

    def scan(self, roots: list[Path], label: str):
        result = ScanResult(started=time.time())
        cutoff = time.time() - RECENT_DAYS * 24 * 60 * 60
        stack = list(roots)
        visited = set()

        while stack and not self.cancel.is_set():
            directory = stack.pop()
            try:
                # Avoid revisiting the same physical directory.
                try:
                    stat = directory.stat(follow_symlinks=False)
                    identity = (stat.st_dev, stat.st_ino)
                    if identity in visited:
                        continue
                    visited.add(identity)
                except OSError:
                    pass

                with os.scandir(directory) as entries:
                    for entry in entries:
                        if self.cancel.is_set():
                            break
                        try:
                            if entry.is_symlink():
                                result.skipped_links += 1
                                continue

                            # Windows junctions and other reparse points:
                            # do not descend into them.
                            try:
                                attrs = getattr(entry.stat(follow_symlinks=False),
                                                "st_file_attributes", 0)
                                reparse = getattr(
                                    __import__("stat"), "FILE_ATTRIBUTE_REPARSE_POINT", 0x400
                                )
                                if attrs & reparse:
                                    result.skipped_links += 1
                                    continue
                            except OSError:
                                result.inaccessible += 1
                                continue

                            if entry.is_dir(follow_symlinks=False):
                                result.folders += 1
                                stack.append(Path(entry.path))
                            elif entry.is_file(follow_symlinks=False):
                                info = entry.stat(follow_symlinks=False)
                                result.files += 1
                                size = max(0, info.st_size)
                                result.bytes_seen += size
                                if size >= LARGE_FILE_BYTES:
                                    result.large_files += 1
                                if info.st_mtime >= cutoff:
                                    result.recent_files += 1

                            if result.files and result.files % 250 == 0:
                                self.emit("progress", files=result.files,
                                          folders=result.folders,
                                          current=str(directory))
                        except (PermissionError, OSError):
                            result.inaccessible += 1

            except (PermissionError, OSError):
                result.inaccessible += 1

        result.cancelled = self.cancel.is_set()
        result.finished = time.time()
        self.emit("done", result=result, label=label)


class ConfigKitRecoveryApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("940x700")
        self.root.minsize(760, 570)
        self.root.configure(bg=BG)

        self.events: queue.Queue = queue.Queue()
        self.cancel_event = threading.Event()
        self.scan_thread: threading.Thread | None = None
        self.scanning = False
        self.last_result: ScanResult | None = None

        self._setup_style()
        self._build_ui()
        self.root.after(120, self._poll_events)

    def _setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "VIP.Horizontal.TProgressbar",
            troughcolor=PANEL_ALT,
            background=GOLD,
            bordercolor=PANEL_ALT,
            lightcolor=GOLD_BRIGHT,
            darkcolor=GOLD,
        )

    def _label(self, parent, text, size=10, color=TEXT, bold=False):
        return tk.Label(
            parent, text=text, bg=parent.cget("bg"), fg=color,
            font=("Segoe UI", size, "bold" if bold else "normal")
        )

    def _button(self, parent, text, command, primary=False):
        bg = GOLD if primary else PANEL_ALT
        fg = "#171522" if primary else TEXT
        button = tk.Button(
            parent, text=text, command=command,
            bg=bg, fg=fg, activebackground=GOLD_BRIGHT,
            activeforeground="#171522", relief="flat", bd=0,
            padx=18, pady=11, cursor="hand2",
            font=("Segoe UI", 10, "bold"),
            disabledforeground="#68738a"
        )
        return button

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=26, pady=(22, 12))

        title_row = tk.Frame(header, bg=BG)
        title_row.pack(fill="x")
        self._label(title_row, "CONFIGKIT", 12, GOLD, True).pack(side="left")
        self._label(title_row, "  RECOVERY", 12, TEXT, True).pack(side="left")
        self._label(title_row, "VIP EDITION  ✦", 9, PURPLE, True).pack(side="right")

        self._label(header, "Read-only system scan", 23, TEXT, True).pack(
            anchor="w", pady=(10, 2)
        )
        self._label(
            header,
            "Inspect file and folder metadata without changing your files.",
            10, MUTED
        ).pack(anchor="w")

        warning = tk.Frame(self.root, bg="#332b1a", highlightbackground="#6d5726",
                           highlightthickness=1)
        warning.pack(fill="x", padx=26, pady=(4, 14))
        self._label(
            warning,
            "🔒  READ-ONLY MODE  •  No file contents are opened or changed.",
            10, GOLD_BRIGHT, True
        ).pack(anchor="w", padx=14, pady=11)

        modes = tk.Frame(self.root, bg=BG)
        modes.pack(fill="x", padx=26)
        self._mode_card(
            modes, "⚡ QUICK SCAN",
            "Checks common personal folders such as Desktop, Documents and Downloads.",
            self.quick_scan, 0
        )
        self._mode_card(
            modes, "✦ FULL SCAN",
            "Checks available fixed drives. This may take a long time.",
            self.full_scan, 1
        )
        self._mode_card(
            modes, "⌖ CUSTOM SCAN",
            "Choose a folder to inspect.",
            self.custom_scan, 2
        )

        results = tk.Frame(self.root, bg=PANEL, highlightbackground="#293653",
                           highlightthickness=1)
        results.pack(fill="both", expand=True, padx=26, pady=16)

        top = tk.Frame(results, bg=PANEL)
        top.pack(fill="x", padx=18, pady=(16, 8))
        self._label(top, "SCAN OVERVIEW", 11, GOLD, True).pack(side="left")
        self.status = self._label(top, "Ready for a scan", 9, MUTED)
        self.status.pack(side="right")

        self.progress = ttk.Progressbar(
            results, mode="indeterminate", style="VIP.Horizontal.TProgressbar"
        )
        self.progress.pack(fill="x", padx=18, pady=(2, 12))

        stats = tk.Frame(results, bg=PANEL)
        stats.pack(fill="x", padx=12, pady=4)
        self.stat_values = {}
        cards = [
            ("FILES", "files"), ("FOLDERS", "folders"),
            ("TOTAL SIZE", "size"), ("LARGE FILES", "large"),
            ("RECENT FILES", "recent"), ("ACCESS WARNINGS", "warnings")
        ]
        for index, (caption, key) in enumerate(cards):
            card = tk.Frame(stats, bg=PANEL_ALT, padx=12, pady=12)
            card.grid(row=index // 3, column=index % 3, sticky="nsew",
                      padx=6, pady=6)
            self._label(card, caption, 8, MUTED, True).pack(anchor="w")
            value = self._label(card, "—", 17, TEXT, True)
            value.pack(anchor="w", pady=(5, 0))
            self.stat_values[key] = value
        for col in range(3):
            stats.grid_columnconfigure(col, weight=1)

        self.detail = tk.Label(
            results,
            text="Choose a scan mode to begin.",
            bg=PANEL, fg=MUTED, anchor="w",
            justify="left", wraplength=820,
            font=("Segoe UI", 9)
        )
        self.detail.pack(fill="x", padx=18, pady=(12, 8))

        footer = tk.Frame(results, bg=PANEL)
        footer.pack(fill="x", padx=18, pady=(4, 16))
        self.cancel_button = self._button(footer, "Cancel scan", self.cancel_scan)
        self.cancel_button.pack(side="left")
        self.cancel_button.configure(state="disabled")
        self._label(
            footer, "ConfigKit Recovery • Scanner preview",
            8, MUTED
        ).pack(side="right")

    def _mode_card(self, parent, title, description, command, column):
        card = tk.Frame(parent, bg=PANEL, highlightbackground="#293653",
                        highlightthickness=1, padx=14, pady=13)
        card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
        parent.grid_columnconfigure(column, weight=1)
        self._label(card, title, 11, GOLD_BRIGHT, True).pack(anchor="w")
        self._label(card, description, 9, MUTED).pack(
            anchor="w", pady=(7, 12)
        )
        self._button(card, "Start scan  →", command, primary=(column == 0)).pack(
            anchor="w"
        )

    def _set_busy(self, busy: bool, label: str):
        self.scanning = busy
        self.status.configure(text=label, fg=GOLD if busy else MUTED)
        if busy:
            self.progress.start(12)
            self.cancel_button.configure(state="normal")
        else:
            self.progress.stop()
            self.cancel_button.configure(state="disabled")

    def _start_scan(self, roots: list[Path], label: str):
        if self.scanning:
            return
        roots = [p for p in roots if p.exists() and p.is_dir()]
        if not roots:
            messagebox.showinfo(APP_TITLE, "No accessible folders were found for this scan.")
            return

        self.cancel_event.clear()
        self._set_busy(True, f"{label} in progress…")
        self.detail.configure(text="Reading directory and file metadata. Your files are not being changed.")
        for key in self.stat_values:
            self.stat_values[key].configure(text="—")

        scanner = Scanner(self.events, self.cancel_event)
        self.scan_thread = threading.Thread(
            target=scanner.scan, args=(roots, label), daemon=True
        )
        self.scan_thread.start()

    def quick_scan(self):
        home = Path.home()
        names = ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"]
        roots = [home / name for name in names]
        roots = [p for p in roots if p.is_dir()]
        if not roots:
            roots = [home]
        self._start_scan(roots, "Quick scan")

    def full_scan(self):
        if os.name != "nt":
            messagebox.showinfo(
                APP_TITLE,
                "Full scan is designed for Windows fixed drives. Use Custom Scan on this system."
            )
            return
        if not messagebox.askyesno(
            APP_TITLE,
            "A full scan checks available fixed drives and may take a long time.\n\n"
            "It remains read-only. Continue?"
        ):
            return
        roots = []
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            drive = Path(f"{letter}:\\")
            if drive.exists():
                roots.append(drive)
        self._start_scan(roots, "Full scan")

    def custom_scan(self):
        selected = filedialog.askdirectory(title="Choose a folder to scan")
        if selected:
            self._start_scan([Path(selected)], "Custom scan")

    def cancel_scan(self):
        if self.scanning:
            self.cancel_event.set()
            self.status.configure(text="Cancelling…", fg=RED)

    @staticmethod
    def _format_size(number: int) -> str:
        value = float(number)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if value < 1024 or unit == "TB":
                return f"{value:,.1f} {unit}"
            value /= 1024
        return f"{number:,} B"

    def _poll_events(self):
        try:
            while True:
                kind, data = self.events.get_nowait()
                if kind == "progress":
                    self.status.configure(
                        text=f"Scanning… {data['files']:,} files",
                        fg=GOLD
                    )
                    self.detail.configure(
                        text=f"Current folder: {data['current']}"
                    )
                elif kind == "done":
                    self._finish_scan(data["result"], data["label"])
        except queue.Empty:
            pass
        self.root.after(120, self._poll_events)

    def _finish_scan(self, result: ScanResult, label: str):
        self.last_result = result
        self._set_busy(False, "Scan cancelled" if result.cancelled else "Scan complete")
        self.stat_values["files"].configure(text=f"{result.files:,}")
        self.stat_values["folders"].configure(text=f"{result.folders:,}")
        self.stat_values["size"].configure(text=self._format_size(result.bytes_seen))
        self.stat_values["large"].configure(text=f"{result.large_files:,}")
        self.stat_values["recent"].configure(text=f"{result.recent_files:,}")
        self.stat_values["warnings"].configure(text=f"{result.inaccessible:,}")

        duration = max(0, result.finished - result.started)
        self.detail.configure(
            text=(
                f"{label} {'was cancelled' if result.cancelled else 'finished'} in "
                f"{duration:.1f} seconds.  "
                f"Skipped links/reparse points: {result.skipped_links:,}.  "
                f"Access warnings: {result.inaccessible:,}.  "
                f"Large files are at least 500 MB; recent files were modified "
                f"within the last {RECENT_DAYS} days. "
                f"No file contents were opened and no files were changed."
            )
        )


def main():
    root = tk.Tk()
    ConfigKitRecoveryApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
