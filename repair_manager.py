"""ConfigKit Recovery — VIP Repair Centre.
Python 3.10+ / Windows desktop / standard library only.

Safety-first repair utilities for ConfigKit ZIP backups:
- Inspect ZIP archives and report problems.
- Recover readable entries into a NEW archive (never overwrite the source).
- Rebuild a missing/invalid ConfigKit manifest.
- Run read-only Windows health checks and show guided next steps.
No registry edits, system-file replacement, disk formatting, or automatic OS changes.
Run: python repair_manager.py
"""
from __future__ import annotations

import json
import os
import queue
import shutil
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
MAX_MEMBER_SIZE = 4 * 1024 * 1024 * 1024
MAX_TOTAL_SIZE = 20 * 1024 * 1024 * 1024


def safe_name(name: str) -> str | None:
    if not name or "\x00" in name:
        return None
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if normalized.startswith("/") or path.is_absolute():
        return None
    if any(part in ("..", "") for part in path.parts):
        return None
    if path.parts and ":" in path.parts[0]:
        return None
    if any(":" in part for part in path.parts):
        return None
    return "/".join(part for part in path.parts if part not in (".", ""))


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for n in range(1, 100000):
        candidate = path.with_name(f"{path.stem}_repaired_{n}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise FileExistsError("Could not choose a new output filename.")


def inspect_zip(path: Path, cancel: threading.Event, notify):
    findings = []
    readable = []
    total = 0
    manifest = None
    with zipfile.ZipFile(path, "r") as zf:
        infos = zf.infolist()
        for index, info in enumerate(infos, 1):
            if cancel.is_set():
                raise InterruptedError("Inspection cancelled.")
            name = info.filename
            safe = safe_name(name)
            if safe is None:
                findings.append(("Blocked unsafe path", name))
                continue
            if info.file_size > MAX_MEMBER_SIZE:
                findings.append(("Entry exceeds safety limit", name))
                continue
            if not info.is_dir():
                total += info.file_size
                if total > MAX_TOTAL_SIZE:
                    raise ValueError("Archive exceeds the 20 GB safety limit.")
            if name == "configkit_backup_manifest.json" and not info.is_dir():
                try:
                    raw = zf.read(info)
                    if len(raw) <= 2 * 1024 * 1024:
                        manifest = json.loads(raw.decode("utf-8"))
                    else:
                        findings.append(("Manifest is too large", name))
                except Exception:
                    findings.append(("Manifest is missing or invalid", name))
            readable.append((info, safe))
            notify(index, max(1, len(infos)), f"Checking {name}")
        try:
            bad = zf.testzip()
            if bad:
                findings.append(("CRC/integrity check failed", bad))
            else:
                findings.append(("ZIP integrity test", "Passed"))
        except Exception as exc:
            findings.append(("ZIP integrity test error", str(exc)))
    if manifest is None:
        findings.append(("ConfigKit manifest", "Missing or unreadable; can be rebuilt"))
    else:
        findings.append(("ConfigKit manifest", "Found and readable"))
    return readable, findings, manifest, total


def repair_zip(source: Path, destination: Path, cancel: threading.Event, notify):
    """Copy readable safe entries to a new ZIP; skip entries that cannot be read."""
    source = source.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source == destination.resolve():
        raise ValueError("Repair output must be a different file from the source.")
    repaired_entries = []
    skipped = []
    manifest_seen = False
    try:
        zin = zipfile.ZipFile(source, "r")
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Cannot open this ZIP archive: {exc}") from exc

    temp = destination.with_suffix(destination.suffix + ".partial")
    try:
        with zin, zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zout:
            infos = zin.infolist()
            for index, info in enumerate(infos, 1):
                if cancel.is_set():
                    raise InterruptedError("Repair cancelled.")
                name = safe_name(info.filename)
                if name is None:
                    skipped.append({"path": info.filename, "reason": "Unsafe path"})
                    continue
                if info.file_size > MAX_MEMBER_SIZE:
                    skipped.append({"path": name, "reason": "Entry exceeds safety limit"})
                    continue
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    skipped.append({"path": name, "reason": "Symbolic link blocked"})
                    continue
                try:
                    if info.is_dir():
                        zout.writestr(name.rstrip("/") + "/", "")
                    else:
                        data = zin.read(info)
                        zout.writestr(name, data)
                        if name == "configkit_backup_manifest.json":
                            manifest_seen = True
                    repaired_entries.append(name)
                except Exception as exc:
                    skipped.append({"path": name, "reason": str(exc)})
                notify(index, max(1, len(infos) + 1), f"Recovering {name}")

            if not manifest_seen:
                manifest = {
                    "product": "ConfigKit Recovery",
                    "manifest_rebuilt": True,
                    "rebuilt_local": datetime.now().astimezone().isoformat(),
                    "note": "This manifest was reconstructed from the recovered archive entries.",
                    "recovered_entries": repaired_entries,
                    "skipped_entries": skipped,
                }
                zout.writestr("configkit_backup_manifest.json", json.dumps(manifest, indent=2))
            report = {
                "product": "ConfigKit Recovery Repair Centre",
                "source_archive": str(source),
                "created_local": datetime.now().astimezone().isoformat(),
                "recovered_entry_count": len(repaired_entries),
                "skipped_entry_count": len(skipped),
                "manifest_rebuilt": not manifest_seen,
                "skipped_entries": skipped,
            }
            zout.writestr("configkit_repair_report.json", json.dumps(report, indent=2))
        if cancel.is_set():
            raise InterruptedError("Repair cancelled.")
        # Test the new archive before promoting the temporary output.
        with zipfile.ZipFile(temp, "r") as check:
            bad = check.testzip()
            if bad:
                raise zipfile.BadZipFile(f"Repaired archive verification failed: {bad}")
        temp.replace(destination)
        return destination, report
    except Exception:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def windows_diagnostics():
    """Read-only checks only; do not run repair commands or modify Windows."""
    results = []
    results.append(("Operating system", os.name + " / " + os.environ.get("OS", "unknown")))
    results.append(("Python runtime", os.sys.version.split()[0]))
    results.append(("Current user folder", str(Path.home())))
    results.append(("Temporary folder exists", str(Path(os.environ.get("TEMP", "/tmp")).exists())))
    results.append(("Disk usage", ""))
    try:
        usage = shutil.disk_usage(Path.home())
        results[-1] = ("Disk usage", f"{usage.free / (1024**3):.1f} GB free of {usage.total / (1024**3):.1f} GB")
    except OSError as exc:
        results[-1] = ("Disk usage", f"Could not read: {exc}")
    for key in ("SystemRoot", "WINDIR", "TEMP", "TMP"):
        value = os.environ.get(key)
        results.append((f"{key} environment setting", value or "Not set"))
    return results


class RepairCentre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Repair Centre")
        self.geometry("930x740")
        self.minsize(760, 630)
        self.configure(bg=BG)
        self.archive_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.events = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker = None
        self.findings = []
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
        self.label(header, "VIP Repair Centre", 25, FG, True).pack(anchor="w")
        self.label(header, "Inspect backup health, recover readable files, and review Windows diagnostics.",
                   10, MUTED).pack(anchor="w")

        body = tk.Frame(self, bg=BG, padx=24)
        body.pack(fill="both", expand=True)

        source = self.card(body)
        source.pack(fill="x", pady=6)
        self.label(source, "01  BACKUP TO INSPECT", 10, GOLD, True).pack(anchor="w")
        self._path_row(source, "ZIP backup", self.archive_var, self._choose_archive)
        self._path_row(source, "New repaired ZIP output", self.output_var, self._choose_output)
        row = tk.Frame(source, bg=PANEL)
        row.pack(fill="x", pady=(4, 0))
        self.button(row, "⌕  Inspect backup", self._inspect, True).pack(side="left")
        self.button(row, "✦  Repair to new ZIP", self._repair).pack(side="left", padx=8)
        self.button(row, "Windows diagnostics", self._diagnostics).pack(side="right")

        findings = self.card(body)
        findings.pack(fill="both", expand=True, pady=6)
        self.label(findings, "02  HEALTH REPORT & FINDINGS", 10, GOLD, True).pack(anchor="w")
        self.findings_box = tk.Text(findings, height=12, bg="#130f22", fg="#ded7f1",
                                    relief="flat", font=("Consolas", 9), wrap="word",
                                    state="disabled")
        self.findings_box.pack(fill="both", expand=True, pady=8)

        progress = self.card(body)
        progress.pack(fill="x", pady=6)
        self.status = self.label(progress, "Ready — choose a ZIP backup to inspect.", 9, MUTED)
        self.status.pack(anchor="w")
        self.bar = ttk.Progressbar(progress, mode="determinate", maximum=100)
        self.bar.pack(fill="x", pady=7)
        self.log = tk.Text(progress, height=3, bg="#130f22", fg="#ded7f1",
                           relief="flat", font=("Consolas", 9), state="disabled")
        self.log.pack(fill="x")
        row = tk.Frame(body, bg=BG)
        row.pack(fill="x", pady=8)
        self.button(row, "Cancel", self._cancel).pack(side="left")
        self.label(body, "Repairs always create a separate output archive. The original backup is never overwritten.",
                   9, GREEN).pack(anchor="w", pady=(0, 8))

    def _path_row(self, parent, title, variable, command):
        self.label(parent, title, 9, MUTED).pack(anchor="w")
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", pady=(2, 5))
        tk.Entry(row, textvariable=variable, bg="#2a2340", fg=FG,
                 insertbackground=FG, relief="flat").pack(side="left", fill="x", expand=True, ipady=6)
        self.button(row, "Browse", command).pack(side="left", padx=(7, 0))

    def _choose_archive(self):
        value = filedialog.askopenfilename(title="Choose ZIP backup",
            filetypes=(("ZIP backups", "*.zip"), ("All files", "*.*")))
        if value:
            self.archive_var.set(value)
            src = Path(value)
            self.output_var.set(str(src.with_name(src.stem + "_repaired.zip")))

    def _choose_output(self):
        value = filedialog.asksaveasfilename(title="Save repaired archive as",
            defaultextension=".zip", filetypes=(("ZIP archive", "*.zip"),))
        if value:
            self.output_var.set(value)

    def _set_report(self, lines):
        self.findings_box.configure(state="normal")
        self.findings_box.delete("1.0", "end")
        self.findings_box.insert("end", "\n".join(lines))
        self.findings_box.configure(state="disabled")

    def _append_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _inspect(self):
        path = Path(self.archive_var.get())
        if not path.is_file():
            messagebox.showinfo("Choose backup", "Select an existing ZIP file first.")
            return
        self._launch("inspect", path)

    def _repair(self):
        source = Path(self.archive_var.get())
        output = Path(self.output_var.get())
        if not source.is_file() or not self.output_var.get():
            messagebox.showinfo("Choose paths", "Select a source ZIP and a new output filename.")
            return
        if source.resolve() == output.resolve():
            messagebox.showerror("Choose a new filename", "The repaired archive must be saved separately.")
            return
        if output.exists():
            if not messagebox.askyesno("Output exists",
                "The selected output already exists. A new unique filename will be chosen. Continue?"):
                return
            output = unique_path(output)
            self.output_var.set(str(output))
        if not messagebox.askyesno("Confirm repair",
            "Create a separate repaired ZIP from readable entries?\n\nThe original archive will remain unchanged."):
            return
        self._launch("repair", source, output)

    def _launch(self, action, *args):
        if self.worker and self.worker.is_alive():
            return
        self.cancel_event.clear()
        self.bar["value"] = 0
        self.status.configure(text="Working…")
        self.worker = threading.Thread(target=self._run, args=(action, *args), daemon=True)
        self.worker.start()

    def _run(self, action, *args):
        try:
            if action == "inspect":
                readable, findings, manifest, total = inspect_zip(
                    args[0], self.cancel_event,
                    lambda d, t, m: self.events.put(("progress", d, t, m)))
                self.events.put(("inspect_done", readable, findings, manifest, total))
            else:
                result = repair_zip(args[0], args[1], self.cancel_event,
                    lambda d, t, m: self.events.put(("progress", d, t, m)))
                self.events.put(("repair_done", result))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _diagnostics(self):
        lines = ["READ-ONLY WINDOWS / RUNTIME DIAGNOSTICS", "=" * 42]
        lines.extend(f"{name}: {value}" for name, value in windows_diagnostics())
        lines += ["", "No Windows settings or system files were changed.",
                  "For Windows system repair, use Windows' built-in support and recovery settings."]
        self._set_report(lines)
        self.status.configure(text="Read-only diagnostics complete.")

    def _cancel(self):
        if self.worker and self.worker.is_alive():
            self.cancel_event.set()
            self.status.configure(text="Cancelling safely…")

    def _poll(self):
        try:
            while True:
                item = self.events.get_nowait()
                kind = item[0]
                if kind == "progress":
                    _, done, total, msg = item
                    self.bar["value"] = min(100, done / max(1, total) * 100)
                    self.status.configure(text=msg)
                elif kind == "inspect_done":
                    _, readable, findings, manifest, total = item
                    self.findings = findings
                    lines = [f"Readable safe entries: {len(readable)}",
                             f"Uncompressed size: {total / (1024**2):.1f} MB",
                             f"Manifest: {'available' if manifest is not None else 'missing/unreadable'}",
                             "", "FINDINGS", "-" * 42]
                    lines.extend(f"[{level}] {detail}" for level, detail in findings)
                    self._set_report(lines)
                    self.status.configure(text="Inspection complete — review findings before repair.")
                    self._append_log("Archive inspection completed.")
                elif kind == "repair_done":
                    output, report = item[1]
                    self.bar["value"] = 100
                    self.status.configure(text="✓ Repaired archive created and verified.")
                    self._set_report([
                        "REPAIR COMPLETED",
                        f"Output: {output}",
                        f"Recovered entries: {report['recovered_entry_count']}",
                        f"Skipped entries: {report['skipped_entry_count']}",
                        f"Manifest rebuilt: {report['manifest_rebuilt']}",
                        "", "The original archive was not modified."
                    ])
                    messagebox.showinfo("Repair complete",
                        f"New archive created:\n{output}\n\n"
                        f"Recovered entries: {report['recovered_entry_count']}\n"
                        f"Skipped entries: {report['skipped_entry_count']}")
                elif kind == "error":
                    self.status.configure(text="Operation could not complete.")
                    messagebox.showerror("Repair Centre", item[1])
        except queue.Empty:
            pass
        self.after(120, self._poll)


if __name__ == "__main__":
    RepairCentre().mainloop()
