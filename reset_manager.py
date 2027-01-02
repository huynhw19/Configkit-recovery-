"""ConfigKit Recovery — VIP Reset Centre.
Python 3.10+ / Tkinter / standard library only.

Resets ConfigKit Recovery-owned settings and data only. It never resets Windows,
formats disks, edits the registry, deletes arbitrary user folders, or touches
the repository's Python modules. A disaster-recovery snapshot is the final step.
Run: python reset_manager.py
"""
from __future__ import annotations

import json
import shutil
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk
from app_paths import user_data_dir

ROOT = user_data_dir()
STATE_FILE = ROOT / "configkit_reset_state.json"
TASK_FILE = ROOT / "configkit_tasks.json"
LOG_FILE = ROOT / "configkit_error_logs.jsonl"
SNAPSHOT_DIR = ROOT / "recovery_snapshots"

BG, PANEL, GOLD = "#100d20", "#1b1630", "#f5c96a"
PURPLE, FG, MUTED = "#9b7bff", "#f5f1ff", "#b9b0d1"
GREEN, AMBER, RED = "#75dfad", "#f2c879", "#ff8295"

# Every target is a fixed path owned by this application. No user-supplied paths.
OPTIONS = [
    ("Reset saved task list", "tasks", "Clears ConfigKit's own task JSON file."),
    ("Clear ConfigKit error logs", "logs", "Clears configkit_error_logs.jsonl."),
    ("Reset Status Centre filters", "status_filter", "Restores the default status filter."),
    ("Reset Task Manager view", "task_view", "Restores the default task-list view."),
    ("Reset Error Log filters", "log_filter", "Restores the default log filters."),
    ("Reset theme preference", "theme", "Restores the built-in VIP theme setting."),
    ("Reset window layout preferences", "window_layout", "Restores default window layout values."),
    ("Clear app cache folder", "cache", "Removes files only from the app-owned cache folder."),
    ("Clear app temporary folder", "temp", "Removes files only from the app-owned temporary folder."),
    ("Clear generated status reports", "status_reports", "Removes generated files from the app-owned status_reports folder."),
    ("Clear generated repair reports", "repair_reports", "Removes generated files from the app-owned repair_reports folder."),
    ("Clear generated restore reports", "restore_reports", "Removes generated files from the app-owned restore_reports folder."),
    ("Reset Scan Centre preferences", "scan_preferences", "Restores Scan Centre preference defaults."),
    ("Reset Backup Centre preferences", "backup_preferences", "Restores Backup Centre preference defaults."),
    ("Reset Restore Centre preferences", "restore_preferences", "Restores Restore Centre preference defaults."),
    ("Reset Repair Centre preferences", "repair_preferences", "Restores Repair Centre preference defaults."),
    ("Reset Error Log Centre preferences", "error_preferences", "Restores Error Log Centre preference defaults."),
    ("Reset Status Centre preferences", "status_preferences", "Restores Status Centre preference defaults."),
    ("Reset all ConfigKit UI preferences", "all_ui", "Resets the app's stored UI preference values."),
    ("Reset all managed app data", "all_managed", "Clears the task list, app log, and app-owned cache/temp/report folders."),
]


def load_state():
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(data):
    STATE_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def clear_owned_folder(folder_name):
    """Clear only a named direct child folder created for app-generated files."""
    allowed = {"cache", "app_temp", "status_reports", "repair_reports", "restore_reports"}
    if folder_name not in allowed:
        raise ValueError("Folder is not on the application-owned allowlist.")
    target = (ROOT / folder_name).resolve()
    if target.parent != ROOT.resolve():
        raise ValueError("Unsafe folder path.")
    if not target.exists():
        return
    if target.is_symlink() or not target.is_dir():
        raise ValueError("Managed target is not a normal directory.")
    for child in target.iterdir():
        if child.is_symlink() or child.is_file():
            child.unlink()
        elif child.is_dir():
            shutil.rmtree(child)


def reset_option(key):
    state = load_state()
    if key == "tasks":
        TASK_FILE.unlink(missing_ok=True)
    elif key == "logs":
        LOG_FILE.write_text("", encoding="utf-8")
    elif key in {"cache", "temp", "status_reports", "repair_reports", "restore_reports"}:
        folder = {"temp": "app_temp"}.get(key, key)
        clear_owned_folder(folder)
    elif key == "all_managed":
        TASK_FILE.unlink(missing_ok=True)
        LOG_FILE.write_text("", encoding="utf-8")
        for folder in ("cache", "app_temp", "status_reports", "repair_reports", "restore_reports"):
            clear_owned_folder(folder)
    elif key == "all_ui":
        state["preferences"] = {}
    else:
        state["preferences"] = state.get("preferences", {})
        state["preferences"].pop(key, None)
    save_state(state)


def create_disaster_snapshot():
    """Final safety step: copy known app state into a timestamped snapshot."""
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    destination = SNAPSHOT_DIR / f"pre_reset_{stamp}"
    destination.mkdir()
    copied = []
    for source in (STATE_FILE, TASK_FILE, LOG_FILE):
        if source.is_file() and not source.is_symlink():
            shutil.copy2(source, destination / source.name)
            copied.append(source.name)
    manifest = {
        "created_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "purpose": "Pre-reset ConfigKit Recovery state snapshot",
        "files_copied": copied,
        "note": "This snapshot covers only the listed ConfigKit-owned state files, not Windows or arbitrary user files.",
    }
    (destination / "snapshot_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return destination, copied


class ResetCentre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Reset Centre")
        self.geometry("900x720")
        self.minsize(720, 560)
        self.configure(bg=BG)
        self._build()

    def label(self, parent, text, size=10, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, relief="flat",
                         bg=GOLD if primary else "#33294d",
                         fg="#241a31" if primary else FG,
                         activebackground=PURPLE, activeforeground="white",
                         font=("Segoe UI", 10, "bold"), padx=12, pady=8,
                         cursor="hand2")

    def _build(self):
        shell = tk.Frame(self, bg=BG)
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg=PANEL, width=195, padx=15, pady=20)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self.label(sidebar, "✦ CONFIGKIT", 15, GOLD, True).pack(anchor="w")
        self.label(sidebar, "RECOVERY VIP", 9, MUTED, True).pack(anchor="w", pady=(2, 24))
        self.label(sidebar, "RESET CENTRE", 9, GOLD, True).pack(anchor="w")
        self.label(sidebar, "20 reset options", 10, FG, True).pack(anchor="w", pady=6)
        self.label(sidebar, "APP-ONLY SAFETY", 8, GREEN, True).pack(anchor="w", pady=(20, 5))
        self.label(sidebar, "No Windows reset.\nNo disk formatting.\nNo registry edits.\nNo arbitrary folders.", 9, MUTED).pack(anchor="w")

        main = tk.Frame(shell, bg=BG, padx=22, pady=18)
        main.pack(side="left", fill="both", expand=True)
        self.label(main, "✦ CONFIGKIT RECOVERY", 11, GOLD, True).pack(anchor="w")
        self.label(main, "VIP Reset Centre", 25, FG, True).pack(anchor="w", pady=(2, 3))
        self.label(main, "Choose a specific ConfigKit reset. Read the description before confirming.", 10, MUTED).pack(anchor="w", pady=(0, 12))

        warning = tk.Frame(main, bg="#382334", padx=13, pady=10)
        warning.pack(fill="x", pady=5)
        self.label(warning, "⚠ Resets can permanently clear selected ConfigKit app data.", 10, AMBER, True).pack(anchor="w")
        self.label(warning, "The final disaster-recovery step creates a snapshot of available app state before the reset.", 9, FG).pack(anchor="w", pady=(4, 0))

        box = tk.Frame(main, bg=PANEL, padx=12, pady=12,
                       highlightbackground="#49375f", highlightthickness=1)
        box.pack(fill="both", expand=True, pady=8)
        self.listbox = tk.Listbox(box, bg="#120e20", fg=FG, selectbackground="#49375f",
                                  font=("Segoe UI", 10), activestyle="none",
                                  highlightthickness=0, relief="flat")
        self.listbox.pack(fill="both", expand=True)
        for title, _key, _desc in OPTIONS:
            self.listbox.insert("end", title)
        self.listbox.selection_set(0)
        self.listbox.bind("<<ListboxSelect>>", self.update_description)

        self.description = self.label(main, OPTIONS[0][2], 9, MUTED)
        self.description.pack(anchor="w", pady=5)
        row = tk.Frame(main, bg=BG)
        row.pack(fill="x", pady=8)
        self.button(row, "Review & reset selected", self.confirm_reset, True).pack(side="left")
        self.button(row, "Disaster recovery snapshot only", self.snapshot_only).pack(side="left", padx=8)

        final = tk.Frame(main, bg="#202c29", padx=13, pady=10)
        final.pack(fill="x", pady=5)
        self.label(final, "LAST STEP — DISASTER RECOVERY", 10, GREEN, True).pack(anchor="w")
        self.label(final, "Creates a timestamped copy of available ConfigKit state files in recovery_snapshots.", 9, FG).pack(anchor="w", pady=(4, 0))
        self.status = self.label(main, "Ready. No reset has been performed.", 9, MUTED)
        self.status.pack(anchor="w", pady=(7, 0))

    def update_description(self, _event=None):
        selection = self.listbox.curselection()
        if selection:
            self.description.configure(text=OPTIONS[selection[0]][2])

    def snapshot_only(self):
        if not messagebox.askyesno("Create disaster-recovery snapshot",
            "Create a snapshot of available ConfigKit task, log and preference files now?",
            icon="question", parent=self):
            return
        try:
            folder, copied = create_disaster_snapshot()
            self.status.configure(text=f"Snapshot created: {folder.name} — {len(copied)} state file(s) copied.")
            messagebox.showinfo("Snapshot complete", f"Saved to:\n{folder}\n\nCopied: {', '.join(copied) if copied else 'No state files existed.'}", parent=self)
        except OSError as exc:
            messagebox.showerror("Snapshot failed", str(exc), parent=self)

    def confirm_reset(self):
        selection = self.listbox.curselection()
        if not selection:
            messagebox.showinfo("Choose an option", "Select one reset option first.", parent=self)
            return
        title, key, description = OPTIONS[selection[0]]
        if not messagebox.askyesno("Confirm reset", f"{title}?\n\n{description}\n\nA disaster-recovery snapshot will be created first. Continue?",
                                   icon="warning", parent=self):
            return
        # Final safety checkpoint: snapshot must succeed before any reset starts.
        try:
            folder, copied = create_disaster_snapshot()
        except OSError as exc:
            messagebox.showerror("Reset cancelled — snapshot failed",
                                 f"No reset was performed because the safety snapshot failed.\n\n{exc}", parent=self)
            return
        if not messagebox.askyesno("Final confirmation",
            f"Safety snapshot created at:\n{folder}\n\nThis is the final step before reset. Apply '{title}' now?",
            icon="warning", parent=self):
            self.status.configure(text=f"Reset cancelled. Safety snapshot kept: {folder.name}")
            return
        try:
            reset_option(key)
            self.status.configure(text=f"Completed: {title}. Safety snapshot: {folder.name}")
            messagebox.showinfo("Reset complete", f"{title} completed.\n\nSafety snapshot: {folder}", parent=self)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Reset failed", f"The reset could not be completed. Snapshot retained at:\n{folder}\n\n{exc}", parent=self)


if __name__ == "__main__":
    ResetCentre().mainloop()
