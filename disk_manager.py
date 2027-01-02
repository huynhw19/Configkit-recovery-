"""ConfigKit Recovery — VIP Disk Manager.
Read-only disk diagnostics and recovery-preparation tools.

Safety: this module does not format, partition, initialize, erase, repair, or
write to disks. It does not attempt file carving or raw-device access.
Python 3.10+ / Tkinter / standard library only.
Run: python disk_manager.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from app_paths import user_data_dir

BG, PANEL, GOLD = "#100d20", "#1b1630", "#f5c96a"
PURPLE, FG, MUTED = "#9b7bff", "#f5f1ff", "#b9b0d1"
GREEN, AMBER, RED = "#75dfad", "#f2c879", "#ff8295"

FEATURES = [
    "1. Detect available drive roots",
    "2. Show drive capacity",
    "3. Show used space",
    "4. Show free space",
    "5. Show usage percentage",
    "6. Refresh drive information",
    "7. Flag low-free-space volumes",
    "8. Identify inaccessible volumes",
    "9. Show filesystem path accessibility",
    "10. Export disk inventory as JSON",
    "11. Export disk inventory as TXT",
    "12. Generate a recovery-preparation report",
    "13. Save timestamped diagnostic snapshots",
    "14. Inspect selected folder size (metadata traversal)",
    "15. Count files in selected folder",
    "16. Count folders in selected folder",
    "17. Skip inaccessible folders safely",
    "18. Read-only Windows physical-disk health summary (optional)",
    "19. Show safe recovery checklist",
    "20. Preserve diagnostic history in app-owned folder",
]

ROOT = user_data_dir()
REPORT_DIR = ROOT / "disk_reports"


def fmt_bytes(value: int) -> str:
    amount = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if amount < 1024 or unit == "PB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} PB"


def get_drives():
    """Return available roots and capacity data without writing to them."""
    roots = []
    if os.name == "nt":
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            root = Path(f"{letter}:\\")
            if root.exists():
                try:
                    usage = shutil.disk_usage(root)
                    roots.append({
                        "drive": str(root),
                        "total": usage.total,
                        "used": usage.used,
                        "free": usage.free,
                        "percent": round((usage.used / usage.total) * 100, 1) if usage.total else 0,
                        "accessible": True,
                    })
                except OSError as exc:
                    roots.append({"drive": str(root), "accessible": False, "error": str(exc)})
    else:
        root = Path("/")
        try:
            usage = shutil.disk_usage(root)
            roots.append({
                "drive": str(root),
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": round((usage.used / usage.total) * 100, 1) if usage.total else 0,
                "accessible": True,
            })
        except OSError as exc:
            roots.append({"drive": str(root), "accessible": False, "error": str(exc)})
    return roots


def folder_metadata_summary(folder: Path):
    """Count metadata only; never opens file contents and skips symlinks."""
    file_count = folder_count = skipped = 0
    total_bytes = 0
    stack = [folder]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            skipped += 1
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            folder_count += 1
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            file_count += 1
                            total_bytes += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        skipped += 1
        except OSError:
            skipped += 1
    return {"folder": str(folder), "files": file_count, "folders": folder_count,
            "bytes": total_bytes, "skipped": skipped}


def windows_health_summary():
    """Optional read-only PowerShell query; returns a friendly message if unavailable."""
    if os.name != "nt":
        return "Windows physical-disk summary is available only on Windows."
    command = [
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-PhysicalDisk | Select-Object FriendlyName,MediaType,HealthStatus,OperationalStatus,Size | ConvertTo-Json -Compress"
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=12, check=False)
        if result.returncode != 0:
            return (result.stderr or "Physical-disk health information is unavailable.").strip()
        return result.stdout.strip() or "No physical-disk health data was returned."
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Could not query physical-disk health: {exc}"


class DiskManager(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Disk Manager")
        self.geometry("980x740")
        self.minsize(760, 580)
        self.configure(bg=BG)
        self.drives = []
        self._build()
        self.refresh()

    def label(self, parent, text, size=10, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, relief="flat",
                         bg=GOLD if primary else "#33294d",
                         fg="#241a31" if primary else FG,
                         activebackground=PURPLE, activeforeground="white",
                         font=("Segoe UI", 9, "bold"), padx=10, pady=7,
                         cursor="hand2")

    def _build(self):
        shell = tk.Frame(self, bg=BG)
        shell.pack(fill="both", expand=True)
        side = tk.Frame(shell, bg=PANEL, width=220, padx=15, pady=20)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.label(side, "✦ CONFIGKIT", 15, GOLD, True).pack(anchor="w")
        self.label(side, "RECOVERY VIP", 9, MUTED, True).pack(anchor="w", pady=(2, 22))
        self.label(side, "DISK MANAGER", 10, GOLD, True).pack(anchor="w")
        self.label(side, "20 recovery features", 10, FG, True).pack(anchor="w", pady=6)
        self.label(side, "READ-ONLY MODE", 9, GREEN, True).pack(anchor="w", pady=(24, 5))
        self.label(side, "No formatting\nNo partition changes\nNo disk writes\nNo destructive repair", 9, MUTED).pack(anchor="w")

        main = tk.Frame(shell, bg=BG, padx=20, pady=18)
        main.pack(side="left", fill="both", expand=True)
        self.label(main, "✦ CONFIGKIT RECOVERY", 10, GOLD, True).pack(anchor="w")
        self.label(main, "VIP Disk Manager", 24, FG, True).pack(anchor="w", pady=(2, 3))
        self.label(main, "Read-only disk inventory, health hints and recovery preparation.", 10, MUTED).pack(anchor="w", pady=(0, 10))

        warning = tk.Frame(main, bg="#382334", padx=12, pady=9)
        warning.pack(fill="x", pady=(0, 10))
        self.label(warning, "⚠ Disk recovery can be delicate. This centre only gathers information and creates reports.", 9, AMBER, True).pack(anchor="w")

        top = tk.Frame(main, bg=BG)
        top.pack(fill="x")
        self.button(top, "↻ Refresh drives", self.refresh, True).pack(side="left")
        self.button(top, "Export JSON", lambda: self.export("json")).pack(side="left", padx=6)
        self.button(top, "Export TXT", lambda: self.export("txt")).pack(side="left")
        self.button(top, "Recovery checklist", self.show_checklist).pack(side="right")

        frame = tk.Frame(main, bg=PANEL, padx=10, pady=10)
        frame.pack(fill="both", expand=True, pady=10)
        cols = ("drive", "total", "used", "free", "percent", "status")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=7)
        for col, title, width in [
            ("drive", "Drive", 90), ("total", "Capacity", 115), ("used", "Used", 115),
            ("free", "Free", 115), ("percent", "Used %", 80), ("status", "Status", 180)
        ]:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="w")
        self.tree.pack(fill="both", expand=True)

        self.label(main, "20 recovery features", 12, GOLD, True).pack(anchor="w", pady=(2, 5))
        self.feature_text = tk.Text(main, height=8, bg="#120e20", fg=FG, insertbackground=FG,
                                    relief="flat", font=("Segoe UI", 9), wrap="word")
        self.feature_text.pack(fill="x")
        self.feature_text.insert("1.0", "\n".join(FEATURES))
        self.feature_text.configure(state="disabled")

        row = tk.Frame(main, bg=BG)
        row.pack(fill="x", pady=7)
        self.button(row, "Inspect folder metadata", self.inspect_folder).pack(side="left")
        self.button(row, "Windows disk health summary", self.health_summary).pack(side="left", padx=7)
        self.status = self.label(main, "Ready — no disk changes have been made.", 9, MUTED)
        self.status.pack(anchor="w")

    def refresh(self):
        self.drives = get_drives()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for drive in self.drives:
            if drive.get("accessible"):
                status = "Low free space" if drive["free"] < drive["total"] * 0.10 else "Available"
                self.tree.insert("", "end", values=(
                    drive["drive"], fmt_bytes(drive["total"]), fmt_bytes(drive["used"]),
                    fmt_bytes(drive["free"]), f'{drive["percent"]}%', status
                ))
            else:
                self.tree.insert("", "end", values=(drive["drive"], "—", "—", "—", "—", "Inaccessible"))
        self.status.configure(text=f"Found {len(self.drives)} drive root(s). Read-only scan complete.")

    def export(self, kind):
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
        data = {"created_local": datetime.now().astimezone().isoformat(timespec="seconds"),
                "mode": "read-only", "drives": self.drives, "features": FEATURES}
        path = REPORT_DIR / f"disk_inventory_{stamp}.{kind}"
        try:
            if kind == "json":
                path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            else:
                lines = ["ConfigKit Recovery — Disk Inventory", f"Created: {data['created_local']}", "Mode: read-only", ""]
                for d in self.drives:
                    if d.get("accessible"):
                        lines.append(f"{d['drive']} | capacity {fmt_bytes(d['total'])} | used {fmt_bytes(d['used'])} | free {fmt_bytes(d['free'])} | {d['percent']}% used")
                    else:
                        lines.append(f"{d['drive']} | inaccessible: {d.get('error', 'unknown')}")
                path.write_text("\n".join(lines), encoding="utf-8")
            self.status.configure(text=f"Report saved: {path.name}")
            messagebox.showinfo("Export complete", f"Saved report to:\n{path}", parent=self)
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc), parent=self)

    def inspect_folder(self):
        chosen = filedialog.askdirectory(title="Choose a folder to inspect (metadata only)", parent=self)
        if not chosen:
            return
        summary = folder_metadata_summary(Path(chosen))
        text = (f"Folder: {summary['folder']}\nFiles: {summary['files']}\nFolders: {summary['folders']}\n"
                f"Combined file size: {fmt_bytes(summary['bytes'])}\nSkipped/inaccessible entries: {summary['skipped']}\n\n"
                "This operation reads filesystem metadata only; it does not open file contents.")
        messagebox.showinfo("Folder metadata summary", text, parent=self)
        self.status.configure(text=f"Folder metadata inspected: {summary['files']} files.")

    def health_summary(self):
        result = windows_health_summary()
        window = tk.Toplevel(self)
        window.title("Read-only physical disk health")
        window.configure(bg=BG)
        window.geometry("650x360")
        self.label(window, "Physical disk health summary", 15, GOLD, True).pack(anchor="w", padx=14, pady=12)
        box = tk.Text(window, bg="#120e20", fg=FG, wrap="word", relief="flat", padx=10, pady=10)
        box.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        box.insert("1.0", result)
        box.configure(state="disabled")

    def show_checklist(self):
        messagebox.showinfo("Safe recovery checklist",
            "1. Stop using a drive if it is making unusual noises or repeatedly disconnecting.\n"
            "2. Do not format, initialize or repartition a drive just to make it appear.\n"
            "3. If files matter, avoid writing new data to the affected drive.\n"
            "4. Save this diagnostic report to a different healthy drive.\n"
            "5. Use a trusted recovery professional for failing or physically damaged media.\n"
            "6. Keep a separate backup of important recovered files.\n\n"
            "This app does not perform file recovery or modify disk structures.",
            parent=self)


if __name__ == "__main__":
    DiskManager().mainloop()
