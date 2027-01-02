"""ConfigKit Recovery — VIP Settings Centre.
Local settings for the ConfigKit Recovery desktop application.
Uses only Python's standard library and Tkinter.
Run: python settings_manager.py
"""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from app_paths import user_data_dir

ROOT = user_data_dir()
SETTINGS_FILE = ROOT / "configkit_settings.json"

BG, PANEL, GOLD = "#100d20", "#1b1630", "#f5c96a"
PURPLE, FG, MUTED = "#9b7bff", "#f5f1ff", "#b9b0d1"
GREEN, AMBER = "#75dfad", "#f2c879"

DEFAULTS = {
    "theme": "VIP Purple & Gold",
    "accent": "Gold",
    "font_size": "Medium",
    "window_size": "Remember last size",
    "start_maximized": False,
    "confirm_before_reset": True,
    "confirm_before_clear_logs": True,
    "show_safety_notices": True,
    "show_tooltips": True,
    "remember_last_centre": True,
    "auto_refresh_status": False,
    "refresh_interval": "5 minutes",
    "show_disk_usage_warning": True,
    "low_disk_threshold": "10%",
    "include_hidden_in_scan": False,
    "skip_symlinks": True,
    "scan_metadata_only": True,
    "show_scan_progress": True,
    "save_scan_reports": True,
    "backup_compression": "Balanced",
    "preserve_empty_folders": True,
    "include_hidden_in_backup": False,
    "verify_backup_archives": True,
    "create_backup_manifest": True,
    "calculate_backup_checksums": True,
    "restore_conflicts": "Rename incoming files",
    "preview_before_restore": True,
    "block_unsafe_archive_paths": True,
    "keep_restore_reports": True,
    "repair_to_new_archive": True,
    "never_overwrite_source_archive": True,
    "verify_repaired_archive": True,
    "keep_repair_reports": True,
    "log_level": "INFO",
    "keep_error_logs": True,
    "max_log_view": "500",
    "confirm_before_delete_logs": True,
    "export_format": "JSON",
    "report_folder": "disk_reports",
    "snapshot_folder": "recovery_snapshots",
    "task_sort": "Recently updated",
    "show_completed_tasks": True,
    "confirm_before_delete_task": True,
    "save_window_position": True,
    "compact_sidebar": False,
    "show_feature_numbers": True,
    "check_for_updates_manually": True,
    "anonymous_diagnostics": False,
    "launch_centre_in_new_window": True,
    "restore_defaults_confirmation": True,
}

FEATURES = [
    "01. Theme selection", "02. Accent colour", "03. Font size", "04. Window size preference",
    "05. Start maximized", "06. Confirm before reset", "07. Confirm before clearing logs",
    "08. Show safety notices", "09. Show tooltips", "10. Remember last centre",
    "11. Automatic status refresh", "12. Refresh interval", "13. Disk usage warning",
    "14. Low disk-space threshold", "15. Include hidden files in scans", "16. Skip symbolic links",
    "17. Metadata-only scan mode", "18. Scan progress display", "19. Save scan reports",
    "20. Backup compression level", "21. Preserve empty folders", "22. Include hidden files in backups",
    "23. Verify backup archives", "24. Create backup manifests", "25. Calculate backup checksums",
    "26. Restore conflict behaviour", "27. Preview before restore", "28. Block unsafe archive paths",
    "29. Keep restore reports", "30. Repair to a new archive", "31. Never overwrite source archive",
    "32. Verify repaired archives", "33. Keep repair reports", "34. Error log level",
    "35. Keep error logs", "36. Maximum log entries shown", "37. Confirm before deleting logs",
    "38. Default export format", "39. Report folder name", "40. Snapshot folder name",
    "41. Task sorting", "42. Show completed tasks", "43. Confirm before deleting tasks",
    "44. Save window position", "45. Compact sidebar", "46. Show feature numbers",
    "47. Manual update checks", "48. Anonymous diagnostics (off by default)",
    "49. Launch centres in separate windows", "50. Confirm before restoring defaults",
]

BOOL_KEYS = {
    "start_maximized", "confirm_before_reset", "confirm_before_clear_logs",
    "show_safety_notices", "show_tooltips", "remember_last_centre",
    "auto_refresh_status", "show_disk_usage_warning", "include_hidden_in_scan",
    "skip_symlinks", "scan_metadata_only", "show_scan_progress", "save_scan_reports",
    "preserve_empty_folders", "include_hidden_in_backup", "verify_backup_archives",
    "create_backup_manifest", "calculate_backup_checksums", "preview_before_restore",
    "block_unsafe_archive_paths", "keep_restore_reports", "repair_to_new_archive",
    "never_overwrite_source_archive", "verify_repaired_archive", "keep_repair_reports",
    "keep_error_logs", "confirm_before_delete_logs", "show_completed_tasks",
    "confirm_before_delete_task", "save_window_position", "compact_sidebar",
    "show_feature_numbers", "check_for_updates_manually", "anonymous_diagnostics",
    "launch_centre_in_new_window", "restore_defaults_confirmation",
}

CHOICES = {
    "theme": ["VIP Purple & Gold", "Midnight", "Ocean Blue", "Rainbow"],
    "accent": ["Gold", "Purple", "Blue", "Rainbow"],
    "font_size": ["Small", "Medium", "Large"],
    "window_size": ["Remember last size", "Compact", "Standard", "Large"],
    "refresh_interval": ["1 minute", "5 minutes", "10 minutes", "30 minutes"],
    "low_disk_threshold": ["5%", "10%", "15%", "20%"],
    "backup_compression": ["Fastest", "Balanced", "Maximum"],
    "restore_conflicts": ["Rename incoming files", "Skip existing files"],
    "log_level": ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    "max_log_view": ["100", "250", "500", "1000"],
    "export_format": ["JSON", "TXT"],
    "task_sort": ["Recently updated", "Created first", "Alphabetical"],
}

TEXT_KEYS = {"report_folder", "snapshot_folder"}


def load_settings():
    data = {}
    if SETTINGS_FILE.exists():
        try:
            parsed = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                data = parsed
        except (OSError, json.JSONDecodeError):
            pass
    merged = DEFAULTS.copy()
    for key, value in data.items():
        if key in DEFAULTS and isinstance(value, type(DEFAULTS[key])):
            merged[key] = value
    return merged


class SettingsCentre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Settings Centre")
        self.geometry("980x760")
        self.minsize(760, 600)
        self.configure(bg=BG)
        self.settings = load_settings()
        self.vars = {}
        self._build()

    def label(self, parent, text, size=10, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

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
        side = tk.Frame(shell, bg=PANEL, width=205, padx=15, pady=20)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.label(side, "✦ CONFIGKIT", 15, GOLD, True).pack(anchor="w")
        self.label(side, "RECOVERY VIP", 9, MUTED, True).pack(anchor="w", pady=(2, 22))
        self.label(side, "SETTINGS CENTRE", 10, GOLD, True).pack(anchor="w")
        self.label(side, "50 configurable features", 10, FG, True).pack(anchor="w", pady=6)
        self.label(side, "LOCAL STORAGE", 9, GREEN, True).pack(anchor="w", pady=(24, 5))
        self.label(side, "Settings are stored\nin configkit_settings.json.\nNo account or cloud\nconnection is required.", 9, MUTED).pack(anchor="w")

        main = tk.Frame(shell, bg=BG, padx=20, pady=16)
        main.pack(side="left", fill="both", expand=True)
        self.label(main, "✦ CONFIGKIT RECOVERY", 10, GOLD, True).pack(anchor="w")
        self.label(main, "VIP Settings Centre", 24, FG, True).pack(anchor="w", pady=(2, 3))
        self.label(main, "Personalize the desktop app. Changes are saved locally when you press Save settings.", 9, MUTED).pack(anchor="w", pady=(0, 9))

        top = tk.Frame(main, bg=BG)
        top.pack(fill="x", pady=(0, 8))
        self.button(top, "💾 Save settings", self.save, True).pack(side="left")
        self.button(top, "Restore defaults", self.restore_defaults).pack(side="left", padx=7)
        self.button(top, "Export settings", self.export).pack(side="left")

        self.canvas = tk.Canvas(main, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=BG)
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.canvas_window, width=e.width))
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self._build_fields()

        self.status = self.label(main, "Ready — unsaved changes are kept in this window.", 9, MUTED)
        self.status.pack(anchor="w", pady=(7, 0))

    def _build_fields(self):
        groups = [
            ("Appearance & experience", ["theme", "accent", "font_size", "window_size", "start_maximized", "show_tooltips", "remember_last_centre", "save_window_position", "compact_sidebar", "show_feature_numbers"]),
            ("Safety & confirmations", ["confirm_before_reset", "confirm_before_clear_logs", "show_safety_notices", "confirm_before_delete_task", "confirm_before_delete_logs", "restore_defaults_confirmation"]),
            ("Status & scanning", ["auto_refresh_status", "refresh_interval", "show_disk_usage_warning", "low_disk_threshold", "include_hidden_in_scan", "skip_symlinks", "scan_metadata_only", "show_scan_progress", "save_scan_reports"]),
            ("Backup & restore", ["backup_compression", "preserve_empty_folders", "include_hidden_in_backup", "verify_backup_archives", "create_backup_manifest", "calculate_backup_checksums", "restore_conflicts", "preview_before_restore", "block_unsafe_archive_paths", "keep_restore_reports"]),
            ("Repair & diagnostics", ["repair_to_new_archive", "never_overwrite_source_archive", "verify_repaired_archive", "keep_repair_reports", "log_level", "keep_error_logs", "max_log_view", "export_format"]),
            ("Storage, tasks & application", ["report_folder", "snapshot_folder", "task_sort", "show_completed_tasks", "check_for_updates_manually", "anonymous_diagnostics", "launch_centre_in_new_window"]),
        ]
        for title, keys in groups:
            card = tk.Frame(self.inner, bg=PANEL, padx=12, pady=10,
                            highlightbackground="#49375f", highlightthickness=1)
            card.pack(fill="x", pady=5)
            self.label(card, title, 11, GOLD, True).pack(anchor="w", pady=(0, 6))
            for key in keys:
                row = tk.Frame(card, bg=PANEL)
                row.pack(fill="x", pady=2)
                self.label(row, key.replace("_", " ").capitalize(), 9, FG).pack(side="left", anchor="w")
                default = self.settings[key]
                if key in BOOL_KEYS:
                    var = tk.BooleanVar(value=default)
                    widget = tk.Checkbutton(row, variable=var, bg=PANEL, fg=FG,
                        activebackground=PANEL, activeforeground=GOLD, selectcolor="#33294d",
                        text="Enabled", font=("Segoe UI", 9))
                elif key in CHOICES:
                    var = tk.StringVar(value=default)
                    widget = ttk.Combobox(row, textvariable=var, values=CHOICES[key],
                                          state="readonly", width=24)
                else:
                    var = tk.StringVar(value=str(default))
                    widget = tk.Entry(row, textvariable=var, bg="#120e20", fg=FG,
                                      insertbackground=FG, relief="flat", width=26)
                widget.pack(side="right", padx=4)
                self.vars[key] = var

    def collect(self):
        result = {}
        for key, var in self.vars.items():
            value = var.get()
            if key in TEXT_KEYS:
                value = value.strip()
                if not value or Path(value).name != value or value in {".", ".."}:
                    raise ValueError(f"{key.replace('_', ' ').capitalize()} must be a simple folder name.")
            result[key] = value
        return result

    def save(self):
        try:
            self.settings = self.collect()
            SETTINGS_FILE.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
            self.status.configure(text=f"Saved {len(self.settings)} settings to {SETTINGS_FILE.name}.")
            messagebox.showinfo("Settings saved", f"Your settings were saved locally:\n{SETTINGS_FILE}", parent=self)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not save settings", str(exc), parent=self)

    def restore_defaults(self):
        if self.settings.get("restore_defaults_confirmation", True):
            if not messagebox.askyesno("Restore default settings",
                "Replace all current settings with ConfigKit's defaults? This does not delete backups, reports or other files.",
                icon="warning", parent=self):
                return
        self.settings = DEFAULTS.copy()
        for key, var in self.vars.items():
            var.set(self.settings[key])
        self.save()

    def export(self):
        try:
            data = self.collect()
        except ValueError as exc:
            messagebox.showerror("Invalid setting", str(exc), parent=self)
            return
        target = filedialog.asksaveasfilename(parent=self, title="Export settings",
            defaultextension=".json", filetypes=[("JSON files", "*.json")],
            initialfile="configkit_settings_export.json")
        if not target:
            return
        try:
            Path(target).write_text(json.dumps(data, indent=2), encoding="utf-8")
            self.status.configure(text=f"Settings exported to {Path(target).name}.")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc), parent=self)


if __name__ == "__main__":
    SettingsCentre().mainloop()
