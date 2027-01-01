"""ConfigKit Recovery — VIP About Centre.
Displays product information, centre directory, safety boundaries and credits.
Python 3.10+ / Tkinter standard library only.
Run: python about_manager.py
"""
import tkinter as tk
from tkinter import messagebox

BG, PANEL, GOLD = "#100d20", "#1b1630", "#f5c96a"
PURPLE, FG, MUTED = "#9b7bff", "#f5f1ff", "#b9b0d1"
GREEN, AMBER = "#75dfad", "#f2c879"

CENTRES = [
    ("Status Centre", "status_manager.py", "Read-only application status checks and dashboard."),
    ("Task Manager", "Built into Status Centre", "Create, edit, complete, reopen and delete local tasks."),
    ("Scan Centre", "configkit_recovery.py", "Read-only file and folder metadata scanning."),
    ("Backup Centre", "backup_manager.py", "Create ZIP backups with manifests and integrity checks."),
    ("Restore Centre", "restore_manager.py", "Preview and safely restore ZIP archives without overwriting existing files."),
    ("Repair Centre", "repair_manager.py", "Inspect and recover readable ZIP entries into a new archive."),
    ("Error Log Centre", "error_log_manager.py", "View and manage ConfigKit Recovery's own application logs."),
    ("Reset Centre", "reset_manager.py", "Reset selected app-owned settings and data with confirmation and a pre-reset snapshot."),
    ("Disk Manager", "disk_manager.py", "Read-only drive inventory, capacity information and recovery preparation."),
    ("Settings Centre", "settings_manager.py", "Configure local application preferences and export settings."),
    ("About Centre", "about_manager.py", "Product information, centre directory and safety notes."),
]

SAFETY = [
    "Disk Manager gathers information only; it does not format, partition or erase disks.",
    "Scan Centre inspects filesystem metadata; it does not modify scanned files.",
    "Backup Centre reads selected source files to create archives; it should leave originals unchanged.",
    "Restore Centre restores into a chosen folder and avoids overwriting existing files.",
    "Repair Centre works with ZIP archives and writes recovered output to a new archive.",
    "Reset Centre is limited to ConfigKit-owned data and creates a snapshot before a confirmed reset.",
    "Keep important backups on a separate, healthy storage device.",
    "Do not continue using a drive that appears physically damaged; seek qualified help.",
]

class AboutCentre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — About")
        self.geometry("900x700")
        self.minsize(700, 540)
        self.configure(bg=BG)
        self._build()

    def label(self, parent, text, size=10, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def _build(self):
        shell = tk.Frame(self, bg=BG)
        shell.pack(fill="both", expand=True)
        side = tk.Frame(shell, bg=PANEL, width=200, padx=16, pady=20)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.label(side, "✦ CONFIGKIT", 15, GOLD, True).pack(anchor="w")
        self.label(side, "RECOVERY VIP", 9, MUTED, True).pack(anchor="w", pady=(2, 24))
        self.label(side, "ABOUT CENTRE", 10, GOLD, True).pack(anchor="w")
        self.label(side, "Product information", 9, FG).pack(anchor="w", pady=5)
        self.label(side, "Made for safer\nbackup preparation,\nrecovery workflows\nand diagnostics.", 9, MUTED).pack(anchor="w", pady=(18, 0))

        main = tk.Frame(shell, bg=BG, padx=22, pady=18)
        main.pack(side="left", fill="both", expand=True)
        self.label(main, "✦ CONFIGKIT RECOVERY", 10, GOLD, True).pack(anchor="w")
        self.label(main, "About ConfigKit Recovery", 24, FG, True).pack(anchor="w", pady=(2, 4))
        self.label(main, "One place to inspect, back up, restore and prepare for recovery.", 10, MUTED).pack(anchor="w", pady=(0, 12))

        hero = tk.Frame(main, bg=PANEL, padx=16, pady=14,
                        highlightbackground="#49375f", highlightthickness=1)
        hero.pack(fill="x", pady=5)
        self.label(hero, "🌈 CONFIGKIT RECOVERY", 17, GOLD, True).pack(anchor="w")
        self.label(hero, "A desktop toolkit focused on visibility, safer workflows and keeping recovery information organized.", 10, FG).pack(anchor="w", pady=(7, 3))
        self.label(hero, "Project repository: huynhw19/Configkit-recovery-", 9, PURPLE, True).pack(anchor="w", pady=(5, 0))
        self.label(hero, "GitHub: https://github.com/huynhw19/Configkit-recovery-", 9, MUTED).pack(anchor="w")

        self.label(main, "CENTRE DIRECTORY", 11, GOLD, True).pack(anchor="w", pady=(12, 5))
        directory = tk.Frame(main, bg=PANEL, padx=12, pady=8)
        directory.pack(fill="both", expand=True)
        canvas = tk.Canvas(directory, bg=PANEL, highlightthickness=0)
        scroll = tk.Scrollbar(directory, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=PANEL)
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        win = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win, width=e.width))
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for name, filename, description in CENTRES:
            row = tk.Frame(inner, bg="#241d38", padx=9, pady=6)
            row.pack(fill="x", pady=3)
            self.label(row, name, 10, GOLD, True).pack(anchor="w")
            self.label(row, filename, 8, PURPLE).pack(anchor="w")
            self.label(row, description, 9, FG).pack(anchor="w", pady=(2, 0))

        self.label(main, "SAFETY & IMPORTANT NOTES", 11, GREEN, True).pack(anchor="w", pady=(12, 5))
        notes = tk.Frame(main, bg="#202c29", padx=12, pady=9)
        notes.pack(fill="x")
        self.label(notes, "ConfigKit Recovery is not a substitute for professional data-recovery services.", 9, AMBER, True).pack(anchor="w")
        self.label(notes, "The centres have different scopes. Read each centre's prompts carefully and keep separate backups.", 9, FG).pack(anchor="w", pady=(4, 0))
        self.label(main, "Version: Development build  |  Python standard-library desktop application", 8, MUTED).pack(anchor="w", pady=(9, 0))
        self.label(main, "Centre modules are launched as separate windows from the Status Centre sidebar.", 8, MUTED).pack(anchor="w", pady=(3, 0))

if __name__ == "__main__":
    AboutCentre().mainloop()
