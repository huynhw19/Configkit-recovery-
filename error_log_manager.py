"""ConfigKit Recovery — VIP Error Log Centre.
Python 3.10+ / Tkinter / standard library only.
Manages a dedicated ConfigKit Recovery JSON-lines log file.
It does not read or modify Windows Event Logs.
Run: python error_log_manager.py
"""
from __future__ import annotations

import json
import logging
import os
import threading
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from app_paths import user_data_dir

BG = "#100d20"
PANEL = "#1b1630"
GOLD = "#f5c96a"
PURPLE = "#9b7bff"
FG = "#f5f1ff"
MUTED = "#b9b0d1"
RED = "#ff8295"
AMBER = "#f2c879"
GREEN = "#75dfad"

LOG_PATH = user_data_dir() / "configkit_error_logs.jsonl"
LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def append_log(level: str, message: str, source: str = "ConfigKit Recovery") -> dict:
    """Append one structured entry to the app-owned log file."""
    level = level.upper()
    if level not in LEVELS:
        raise ValueError("Unsupported log level.")
    entry = {
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "level": level,
        "source": str(source)[:120],
        "message": str(message)[:8000],
    }
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_logs():
    entries = []
    if not LOG_PATH.exists():
        return entries, []
    errors = []
    with LOG_PATH.open("r", encoding="utf-8", errors="replace") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                if not isinstance(item, dict):
                    raise ValueError("Entry is not an object")
                entries.append({
                    "timestamp": str(item.get("timestamp", "Unknown")),
                    "level": str(item.get("level", "INFO")).upper(),
                    "source": str(item.get("source", "Unknown")),
                    "message": str(item.get("message", "")),
                })
            except (json.JSONDecodeError, ValueError) as exc:
                errors.append(f"Line {line_number}: {exc}")
    return entries, errors


class ErrorLogCentre(tk.Tk):
    """Standalone viewer and manager for ConfigKit Recovery's own logs."""

    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Error Log Centre")
        self.geometry("1050x760")
        self.minsize(800, 600)
        self.configure(bg=BG)
        self.entries = []
        self.visible_entries = []
        self._build()
        self.refresh()

    def label(self, parent, text, size=10, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def card(self, parent):
        return tk.Frame(parent, bg=PANEL, padx=14, pady=12,
                        highlightbackground="#49375f", highlightthickness=1)

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, relief="flat",
                         bg=GOLD if primary else "#33294d",
                         fg="#241a31" if primary else FG,
                         activebackground=PURPLE, activeforeground="white",
                         font=("Segoe UI", 9, "bold"), padx=11, pady=7,
                         cursor="hand2")

    def _build(self):
        shell = tk.Frame(self, bg=BG)
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg=PANEL, width=205, padx=15, pady=20)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self.label(sidebar, "✦ CONFIGKIT", 15, GOLD, True).pack(anchor="w")
        self.label(sidebar, "RECOVERY VIP", 9, MUTED, True).pack(anchor="w", pady=(2, 24))
        self.label(sidebar, "ERROR LOG CENTRE", 8, MUTED, True).pack(anchor="w")
        self.label(sidebar, "20 logging tools", 10, GOLD, True).pack(anchor="w", pady=(8, 4))
        self.label(sidebar, "Local app logs only.\nNo Windows Event Log access.", 9, MUTED).pack(anchor="w", pady=4)
        self.label(sidebar, "LOG FILE", 8, MUTED, True).pack(anchor="w", pady=(22, 4))
        self.label(sidebar, "configkit_error_logs.jsonl", 9, FG).pack(anchor="w")
        self.label(sidebar, "SAFETY", 8, MUTED, True).pack(anchor="w", pady=(22, 4))
        self.label(sidebar, "Exports may contain\nprivate diagnostic text.\nReview before sharing.", 9, AMBER).pack(anchor="w")

        main = tk.Frame(shell, bg=BG, padx=22, pady=18)
        main.pack(side="left", fill="both", expand=True)
        self.label(main, "✦ CONFIGKIT RECOVERY", 11, GOLD, True).pack(anchor="w")
        self.label(main, "VIP Error Log Centre", 25, FG, True).pack(anchor="w", pady=(2, 3))
        self.label(main, "Capture, search, filter, inspect and export application log entries.", 10, MUTED).pack(anchor="w", pady=(0, 12))

        summary = self.card(main)
        summary.pack(fill="x", pady=5)
        self.summary = self.label(summary, "0 entries", 12, GOLD, True)
        self.summary.pack(anchor="w")
        self.level_summary = self.label(summary, "DEBUG 0  •  INFO 0  •  WARNING 0  •  ERROR 0  •  CRITICAL 0", 9, MUTED)
        self.level_summary.pack(anchor="w", pady=(5, 0))

        controls = self.card(main)
        controls.pack(fill="x", pady=5)
        row = tk.Frame(controls, bg=PANEL)
        row.pack(fill="x", pady=3)
        self.search_var = tk.StringVar()
        search = ttk.Entry(row, textvariable=self.search_var, width=30)
        search.pack(side="left", padx=(0, 7))
        search.insert(0, "")
        search.bind("<KeyRelease>", lambda _e: self.render())
        self.level_var = tk.StringVar(value="All levels")
        levels = ttk.Combobox(row, textvariable=self.level_var, state="readonly",
                              values=("All levels",) + LEVELS, width=14)
        levels.pack(side="left", padx=6)
        levels.bind("<<ComboboxSelected>>", lambda _e: self.render())
        self.button(row, "↻ Refresh", self.refresh, True).pack(side="left", padx=6)
        self.button(row, "＋ Add log", self.add_entry).pack(side="left", padx=6)
        self.button(row, "Export filtered", self.export).pack(side="right", padx=4)
        row2 = tk.Frame(controls, bg=PANEL)
        row2.pack(fill="x", pady=(7, 0))
        self.button(row2, "View details", self.details).pack(side="left", padx=(0, 6))
        self.button(row2, "Copy selected", self.copy_selected).pack(side="left", padx=6)
        self.button(row2, "Clear all logs", self.clear_logs).pack(side="left", padx=6)

        listing = self.card(main)
        listing.pack(fill="both", expand=True, pady=5)
        self.tree = ttk.Treeview(listing, columns=("time", "level", "source", "message"),
                                 show="headings", selectmode="browse")
        for key, title in (("time", "Timestamp"), ("level", "Level"),
                           ("source", "Source"), ("message", "Message")):
            self.tree.heading(key, text=title)
        self.tree.column("time", width=160, stretch=False)
        self.tree.column("level", width=90, stretch=False, anchor="center")
        self.tree.column("source", width=150, stretch=False)
        self.tree.column("message", width=420)
        scroll = ttk.Scrollbar(listing, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for level, color in (("DEBUG", MUTED), ("INFO", GREEN), ("WARNING", AMBER),
                             ("ERROR", RED), ("CRITICAL", RED)):
            self.tree.tag_configure(level, foreground=color)
        self.tree.bind("<Double-1>", lambda _e: self.details())

        self.status = self.label(main, "Ready — managing ConfigKit Recovery's own log file.", 9, MUTED)
        self.status.pack(anchor="w", pady=(6, 0))

    def refresh(self):
        self.entries, errors = read_logs()
        self.render()
        counts = {level: sum(e["level"] == level for e in self.entries) for level in LEVELS}
        self.summary.configure(text=f"{len(self.entries)} log entries")
        self.level_summary.configure(text="  •  ".join(f"{level}: {counts[level]}" for level in LEVELS))
        suffix = f"  |  {len(errors)} malformed line(s) skipped." if errors else ""
        self.status.configure(text=f"Loaded {len(self.entries)} entries from {LOG_PATH.name}.{suffix}")

    def render(self):
        if not hasattr(self, "tree"):
            return
        query = self.search_var.get().strip().casefold()
        level = self.level_var.get()
        self.visible_entries = []
        for item in self.tree.get_children():
            self.tree.delete(item)
        for entry in self.entries:
            if level != "All levels" and entry["level"] != level:
                continue
            searchable = " ".join((entry["timestamp"], entry["level"], entry["source"], entry["message"])).casefold()
            if query and query not in searchable:
                continue
            self.visible_entries.append(entry)
            self.tree.insert("", "end", iid=str(len(self.visible_entries)-1),
                             values=(entry["timestamp"], entry["level"], entry["source"],
                                     entry["message"].replace("\n", " ")[:500]),
                             tags=(entry["level"],))

    def add_entry(self):
        dialog = tk.Toplevel(self)
        dialog.title("Add log entry")
        dialog.configure(bg=PANEL)
        dialog.transient(self)
        dialog.grab_set()
        dialog.geometry("520x330")
        self.label(dialog, "Record a diagnostic note", 14, GOLD, True).pack(anchor="w", padx=16, pady=(16, 8))
        level_var = tk.StringVar(value="ERROR")
        ttk.Combobox(dialog, textvariable=level_var, values=LEVELS, state="readonly").pack(fill="x", padx=16, pady=5)
        source_var = tk.StringVar(value="ConfigKit Recovery")
        ttk.Entry(dialog, textvariable=source_var).pack(fill="x", padx=16, pady=5)
        message = tk.Text(dialog, height=7, wrap="word", bg="#120e20", fg=FG, insertbackground=FG)
        message.pack(fill="both", expand=True, padx=16, pady=6)
        def save():
            text = message.get("1.0", "end").strip()
            if not text:
                messagebox.showwarning("Empty message", "Enter a log message.", parent=dialog)
                return
            try:
                append_log(level_var.get(), text, source_var.get().strip() or "Manual entry")
            except OSError as exc:
                messagebox.showerror("Write failed", str(exc), parent=dialog)
                return
            dialog.destroy()
            self.refresh()
        self.button(dialog, "Save log entry", save, True).pack(anchor="e", padx=16, pady=12)

    def selected_entry(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Select an entry", "Choose a log entry first.", parent=self)
            return None
        return self.visible_entries[int(selection[0])]

    def details(self):
        entry = self.selected_entry()
        if entry is None:
            return
        text = json.dumps(entry, indent=2, ensure_ascii=False)
        messagebox.showinfo("Log entry details", text, parent=self)

    def copy_selected(self):
        entry = self.selected_entry()
        if entry is None:
            return
        self.clipboard_clear()
        self.clipboard_append(json.dumps(entry, ensure_ascii=False))
        self.status.configure(text="Selected log entry copied to clipboard.")

    def export(self):
        if not self.visible_entries:
            messagebox.showinfo("No entries", "There are no visible entries to export.", parent=self)
            return
        path = filedialog.asksaveasfilename(parent=self, title="Export filtered logs",
            defaultextension=".json", initialfile="ConfigKit_Error_Logs.json",
            filetypes=(("JSON file", "*.json"), ("Text file", "*.txt")))
        if not path:
            return
        try:
            if path.lower().endswith(".txt"):
                data = "\n".join(f"{e['timestamp']} [{e['level']}] {e['source']}: {e['message']}" for e in self.visible_entries)
            else:
                data = json.dumps(self.visible_entries, indent=2, ensure_ascii=False)
            Path(path).write_text(data, encoding="utf-8")
            self.status.configure(text=f"Exported {len(self.visible_entries)} entries.")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc), parent=self)

    def clear_logs(self):
        if not self.entries:
            messagebox.showinfo("No logs", "The log file is already empty.", parent=self)
            return
        if not messagebox.askyesno("Clear app logs",
            f"Delete all {len(self.entries)} entries from {LOG_PATH.name}? This cannot be undone.",
            icon="warning", parent=self):
            return
        try:
            LOG_PATH.write_text("", encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Clear failed", str(exc), parent=self)
            return
        self.refresh()
        self.status.configure(text="The ConfigKit Recovery app log file was cleared.")

    # 20 user-facing features:
    # 1 structured JSONL logging; 2 UTC-aware timestamps; 3 severity levels;
    # 4 source labels; 5 append-only recording; 6 persistent local storage;
    # 7 log refresh; 8 total counter; 9 per-level counters; 10 severity filter;
    # 11 text search; 12 timestamp display; 13 source display; 14 detail viewer;
    # 15 clipboard copy; 16 filtered JSON export; 17 filtered TXT export;
    # 18 manual diagnostic entry; 19 malformed-line reporting; 20 confirmed clear.
    # This centre intentionally manages only its own file, not OS event logs.


if __name__ == "__main__":
    ErrorLogCentre().mainloop()
