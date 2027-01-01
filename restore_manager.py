"""ConfigKit Recovery — VIP Restore Centre.
Python 3.10+ / Windows desktop / standard library only.

Safety-first ZIP restore: preview before extraction, block unsafe archive paths,
skip symbolic links, and never overwrite existing files. Run: python restore_manager.py
"""
from __future__ import annotations

import json
import os
import queue
import shutil
import stat
import threading
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

BG = "#100d20"
PANEL = "#1b1630"
GOLD = "#f5c96a"
PURPLE = "#9b7bff"
FG = "#f5f1ff"
MUTED = "#b9b0d1"
GREEN = "#75dfad"
RED = "#ff8295"

# Conservative guardrails against unexpectedly huge archives.
MAX_ENTRY_BYTES = 4 * 1024 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024 * 1024


class RestoreCancelled(Exception):
    pass


def safe_member_name(name: str) -> str | None:
    """Return a normalized relative path, or None for unsafe ZIP member names."""
    if not name or "\x00" in name:
        return None
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or normalized.startswith("//"):
        return None
    path = PurePosixPath(normalized)
    if path.is_absolute() or any(part in ("..", "") for part in path.parts):
        return None
    # Reject Windows drive paths and alternate data stream syntax.
    if path.parts and ":" in path.parts[0]:
        return None
    if any(":" in part for part in path.parts):
        return None
    return "/".join(part for part in path.parts if part not in (".", ""))


def is_symlink_entry(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(mode)


def inspect_archive(archive: Path):
    with zipfile.ZipFile(archive, "r") as zf:
        infos = zf.infolist()
        files = folders = unsafe = links = 0
        total = 0
        valid = []
        manifest = None
        for info in infos:
            if info.filename == "configkit_backup_manifest.json" and not info.is_dir():
                try:
                    raw = zf.read(info)
                    if len(raw) <= 2 * 1024 * 1024:
                        manifest = json.loads(raw.decode("utf-8"))
                except (OSError, UnicodeError, json.JSONDecodeError, zipfile.BadZipFile):
                    manifest = None
            if is_symlink_entry(info):
                links += 1
                continue
            safe = safe_member_name(info.filename)
            if safe is None:
                unsafe += 1
                continue
            if info.file_size > MAX_ENTRY_BYTES:
                unsafe += 1
                continue
            if not info.is_dir():
                total += info.file_size
                if total > MAX_TOTAL_BYTES:
                    raise ValueError("Archive exceeds the 20 GB safety limit.")
                files += 1
            else:
                folders += 1
            valid.append((info, safe))
        return infos, valid, {
            "files": files, "folders": folders, "unsafe": unsafe, "links": links,
            "bytes": total, "manifest": manifest,
        }


def unique_target(path: Path) -> Path:
    """Choose a non-existing sibling name without replacing anything."""
    if not path.exists():
        return path
    parent, name, suffix = path.parent, path.stem, path.suffix
    for index in range(1, 100000):
        candidate = parent / f"{name} (restored {index}){suffix}"
        if not candidate.exists():
            return candidate
    raise FileExistsError(f"Could not find a free name for {path.name}")


def restore_archive(archive: Path, destination: Path, conflict_mode: str,
                    verify: bool, cancel: threading.Event, notify):
    archive = archive.resolve()
    destination = destination.resolve()
    if not archive.is_file():
        raise ValueError("Select an existing ZIP backup.")
    destination.mkdir(parents=True, exist_ok=True)
    if archive == destination or archive in destination.parents:
        # Archive inside destination is allowed, but never extract onto itself.
        pass

    with zipfile.ZipFile(archive, "r") as zf:
        infos, valid, summary = inspect_archive(archive)
        if verify:
            notify(0, max(1, len(valid)), "Checking archive integrity…")
            bad = zf.testzip()
            if bad:
                raise zipfile.BadZipFile(f"Archive integrity check failed: {bad}")

        restored = skipped = 0
        errors = []
        total = max(1, len(valid))
        for index, (info, safe_name) in enumerate(valid, 1):
            if cancel.is_set():
                raise RestoreCancelled()
            relative = Path(*PurePosixPath(safe_name).parts)
            target = (destination / relative).resolve()
            try:
                target.relative_to(destination)
            except ValueError:
                skipped += 1
                errors.append(f"Blocked unsafe path: {safe_name}")
                continue

            if info.is_dir():
                try:
                    target.mkdir(parents=True, exist_ok=True)
                except OSError as exc:
                    skipped += 1
                    errors.append(f"{safe_name}: {exc}")
                notify(index, total, f"Creating folder: {safe_name}")
                continue

            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    if conflict_mode == "Skip":
                        skipped += 1
                        notify(index, total, f"Skipped existing file: {safe_name}")
                        continue
                    target = unique_target(target)
                # Exclusive create ensures an existing file is never overwritten.
                with zf.open(info, "r") as source, target.open("xb") as output:
                    while True:
                        if cancel.is_set():
                            raise RestoreCancelled()
                        block = source.read(1024 * 1024)
                        if not block:
                            break
                        output.write(block)
                restored += 1
                notify(index, total, f"Restored: {safe_name}")
            except RestoreCancelled:
                raise
            except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
                skipped += 1
                errors.append(f"{safe_name}: {exc}")

    report = {
        "archive": str(archive),
        "destination": str(destination),
        "completed_local": datetime.now().astimezone().isoformat(),
        "restored_files": restored,
        "skipped_entries": skipped + summary["unsafe"] + summary["links"],
        "warnings": errors,
    }
    report_path = destination / f"ConfigKit_Restore_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    # Do not overwrite an existing report.
    report_path = unique_target(report_path)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report_path, report


class RestoreCentre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Restore Centre")
        self.geometry("900x720")
        self.minsize(740, 620)
        self.configure(bg=BG)
        self.archive_var = tk.StringVar()
        self.dest_var = tk.StringVar()
        self.conflict_var = tk.StringVar(value="Rename")
        self.verify_var = tk.BooleanVar(value=True)
        self.events = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker = None
        self.valid_members = []
        self.summary = None
        self._build()
        self.after(120, self._poll)

    def label(self, parent, text, size=10, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def card(self, parent):
        return tk.Frame(parent, bg=PANEL, padx=15, pady=12,
                        highlightbackground="#49375f", highlightthickness=1)

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, relief="flat",
                         bg=GOLD if primary else "#33294d",
                         fg="#241a31" if primary else FG,
                         activebackground=PURPLE, activeforeground="white",
                         font=("Segoe UI", 10, "bold"), padx=13, pady=8,
                         cursor="hand2")

    def _build(self):
        header = tk.Frame(self, bg=BG, padx=24, pady=17)
        header.pack(fill="x")
        self.label(header, "✦ CONFIGKIT RECOVERY", 11, GOLD, True).pack(anchor="w")
        self.label(header, "VIP Restore Centre", 25, FG, True).pack(anchor="w")
        self.label(header, "Inspect your backup, choose where it goes, then restore safely.",
                   10, MUTED).pack(anchor="w")

        body = tk.Frame(self, bg=BG, padx=24)
        body.pack(fill="both", expand=True)

        paths = self.card(body)
        paths.pack(fill="x", pady=6)
        self.label(paths, "01  BACKUP & DESTINATION", 10, GOLD, True).pack(anchor="w", pady=(0, 8))
        self._path_row(paths, "ZIP backup file", self.archive_var, self._choose_archive)
        self._path_row(paths, "Restore into folder", self.dest_var, self._choose_destination)
        row = tk.Frame(paths, bg=PANEL)
        row.pack(fill="x", pady=(5, 0))
        self.button(row, "⌕  Inspect backup", self._inspect, True).pack(side="left")
        self.verify_check = tk.Checkbutton(row, text="Verify archive before restoring",
            variable=self.verify_var, bg=PANEL, fg=FG, selectcolor="#302747",
            activebackground=PANEL, activeforeground=FG)
        self.verify_check.pack(side="left", padx=12)

        preview = self.card(body)
        preview.pack(fill="both", expand=True, pady=6)
        self.label(preview, "02  BACKUP PREVIEW", 10, GOLD, True).pack(anchor="w")
        self.summary_label = self.label(preview, "Choose a ZIP file and inspect it to see its contents.",
                                        9, MUTED)
        self.summary_label.pack(anchor="w", pady=6)
        self.tree = ttk.Treeview(preview, columns=("kind", "size"), show="tree headings", height=8)
        self.tree.heading("#0", text="Archive path")
        self.tree.heading("kind", text="Type")
        self.tree.heading("size", text="Size")
        self.tree.column("#0", width=470)
        self.tree.column("kind", width=90, anchor="center")
        self.tree.column("size", width=110, anchor="e")
        self.tree.pack(fill="both", expand=True)

        options = self.card(body)
        options.pack(fill="x", pady=6)
        self.label(options, "03  RESTORE SAFETY", 10, GOLD, True).pack(anchor="w")
        row = tk.Frame(options, bg=PANEL)
        row.pack(fill="x", pady=5)
        self.label(row, "If a file already exists:", 9, MUTED).pack(side="left")
        ttk.Combobox(row, textvariable=self.conflict_var, state="readonly",
                     values=("Rename", "Skip"), width=12).pack(side="left", padx=8)
        self.label(options, "Existing files are never overwritten. Unsafe paths and symbolic links are blocked.",
                   9, GREEN).pack(anchor="w")

        progress = self.card(body)
        progress.pack(fill="x", pady=6)
        self.status = self.label(progress, "Ready — inspect a backup first.", 9, MUTED)
        self.status.pack(anchor="w")
        self.bar = ttk.Progressbar(progress, mode="determinate", maximum=100)
        self.bar.pack(fill="x", pady=7)
        row = tk.Frame(body, bg=BG)
        row.pack(fill="x", pady=8)
        self.restore_button = self.button(row, "✦  Restore Backup", self._restore, True)
        self.restore_button.pack(side="left")
        self.button(row, "Cancel", self._cancel).pack(side="left", padx=8)
        self.label(body, "Preview first. Restore writes into the selected folder and creates a JSON restore report.",
                   9, MUTED).pack(anchor="w", pady=(0, 8))

    def _path_row(self, parent, title, variable, command):
        self.label(parent, title, 9, MUTED).pack(anchor="w")
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", pady=(2, 5))
        tk.Entry(row, textvariable=variable, bg="#2a2340", fg=FG,
                 insertbackground=FG, relief="flat").pack(side="left", fill="x", expand=True, ipady=6)
        self.button(row, "Browse", command).pack(side="left", padx=(7, 0))

    def _choose_archive(self):
        value = filedialog.askopenfilename(title="Choose ConfigKit ZIP backup",
            filetypes=(("ZIP backups", "*.zip"), ("All files", "*.*")))
        if value:
            self.archive_var.set(value)
            if not self.dest_var.get():
                self.dest_var.set(str(Path.home() / "ConfigKit Restored"))

    def _choose_destination(self):
        value = filedialog.askdirectory(title="Choose restore destination")
        if value:
            self.dest_var.set(value)

    def _inspect(self):
        archive = Path(self.archive_var.get())
        if not archive.is_file():
            messagebox.showinfo("Choose backup", "Select an existing ZIP backup first.")
            return
        try:
            infos, valid, summary = inspect_archive(archive)
            self.valid_members, self.summary = valid, summary
            for item in self.tree.get_children():
                self.tree.delete(item)
            for info, safe in valid[:1500]:
                kind = "Folder" if info.is_dir() else "File"
                size = "" if info.is_dir() else self._format_size(info.file_size)
                self.tree.insert("", "end", text=safe, values=(kind, size))
            extra = max(0, len(valid) - 1500)
            self.summary_label.configure(text=(
                f"{summary['files']} files  •  {summary['folders']} folders  •  "
                f"{self._format_size(summary['bytes'])} uncompressed  •  "
                f"{summary['unsafe']} unsafe entries blocked  •  "
                f"{summary['links']} links blocked" +
                (f"  •  {extra} more not shown" if extra else "")
            ))
            manifest = summary["manifest"]
            if manifest:
                self.status.configure(text="Backup inspected — ConfigKit manifest found.")
            else:
                self.status.configure(text="Backup inspected — no readable ConfigKit manifest found.")
            self.bar["value"] = 0
        except (OSError, zipfile.BadZipFile, ValueError) as exc:
            messagebox.showerror("Cannot inspect backup", str(exc))

    @staticmethod
    def _format_size(value):
        units = ("B", "KB", "MB", "GB", "TB")
        amount = float(value)
        for unit in units:
            if amount < 1024 or unit == units[-1]:
                return f"{amount:.1f} {unit}"
            amount /= 1024
        return f"{amount:.1f} TB"

    def _restore(self):
        if self.worker and self.worker.is_alive():
            return
        if not self.valid_members:
            messagebox.showinfo("Inspect first", "Inspect the backup before restoring.")
            return
        if not self.dest_var.get():
            messagebox.showinfo("Choose destination", "Choose a restore destination folder.")
            return
        if not messagebox.askyesno("Confirm restore",
            "Restore the inspected backup into this folder?\n\n" + self.dest_var.get() +
            "\n\nExisting files will not be overwritten."):
            return
        self.cancel_event.clear()
        self.restore_button.configure(state="disabled")
        self.bar["value"] = 0
        args = (Path(self.archive_var.get()), Path(self.dest_var.get()),
                self.conflict_var.get(), self.verify_var.get())
        self.worker = threading.Thread(target=self._worker_restore, args=args, daemon=True)
        self.worker.start()
        self.status.configure(text="Restore running…")

    def _worker_restore(self, archive, destination, conflict, verify):
        try:
            result = restore_archive(archive, destination, conflict, verify,
                self.cancel_event,
                lambda done, total, msg: self.events.put(("progress", done, total, msg)))
            self.events.put(("success", result))
        except RestoreCancelled:
            self.events.put(("cancelled", "Restore cancelled. Files already restored remain in the destination."))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _cancel(self):
        if self.worker and self.worker.is_alive():
            self.cancel_event.set()
            self.status.configure(text="Cancelling safely…")

    def _poll(self):
        try:
            while True:
                kind, *data = self.events.get_nowait()
                if kind == "progress":
                    done, total, msg = data
                    self.bar["value"] = min(100, done / total * 100)
                    self.status.configure(text=msg)
                else:
                    self.restore_button.configure(state="normal")
                    if kind == "success":
                        report_path, report = data[0]
                        self.bar["value"] = 100
                        self.status.configure(text="✓ Restore completed.")
                        messagebox.showinfo("Restore complete",
                            f"Restored files: {report['restored_files']}\n"
                            f"Skipped entries: {report['skipped_entries']}\n\n"
                            f"Report: {report_path}")
                    else:
                        self.status.configure(text=data[0])
                        if kind == "error":
                            messagebox.showerror("Restore failed", data[0])
        except queue.Empty:
            pass
        self.after(120, self._poll)


if __name__ == "__main__":
    RestoreCentre().mainloop()
