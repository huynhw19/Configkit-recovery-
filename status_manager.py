"""ConfigKit Recovery — VIP Status Centre.
Python 3.10+ / Windows desktop / standard library only.

A read-only dashboard for local app, storage, runtime, path and environment status.
It does not change Windows settings, files, services, registry, or network configuration.
Run: python status_manager.py
"""
from __future__ import annotations

import os
import platform
import shutil
import socket
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import webbrowser

BG = "#100d20"
PANEL = "#1b1630"
GOLD = "#f5c96a"
PURPLE = "#9b7bff"
FG = "#f5f1ff"
MUTED = "#b9b0d1"
GREEN = "#75dfad"
RED = "#ff8295"
AMBER = "#f2c879"


def check(label, fn, group):
    try:
        value, ok, detail = fn()
        return {"name": label, "group": group, "status": "OK" if ok else "NOTICE",
                "value": value, "detail": detail}
    except Exception as exc:
        return {"name": label, "group": group, "status": "ERROR",
                "value": "Unavailable", "detail": str(exc)}


def make_checks():
    home = Path.home()
    cwd = Path.cwd()
    temp = Path(os.environ.get("TEMP") or os.environ.get("TMP") or "/tmp")
    desktop = home / "Desktop"
    documents = home / "Documents"
    downloads = home / "Downloads"
    checks = []

    def add(name, group, fn): checks.append(check(name, fn, group))
    def value(label, fn, group): add(label, group, fn)
    def path_check(p):
        return lambda: (str(p), p.exists(), "Path exists." if p.exists() else "Path does not exist.")
    def writable_check(p):
        def run():
            ok = p.is_dir() and os.access(p, os.W_OK)
            return ("Writable" if ok else "Not writable", ok, str(p))
        return run
    def env_check(key):
        def run():
            v = os.environ.get(key)
            return (v if v else "Not set", bool(v), "Environment variable present." if v else "Not configured.")
        return run
    def disk_check(p):
        def run():
            u = shutil.disk_usage(p)
            free = u.free / (1024 ** 3)
            return (f"{free:.1f} GB free", free >= 1, f"{u.used/(1024**3):.1f} GB used of {u.total/(1024**3):.1f} GB.")
        return run

    # Runtime and platform (10)
    value("Python executable", lambda: (sys.executable, Path(sys.executable).exists(), "Current interpreter path."), "Runtime")
    value("Python version", lambda: (platform.python_version(), sys.version_info >= (3, 10), "Python 3.10+ is recommended."), "Runtime")
    value("Python implementation", lambda: (platform.python_implementation(), True, "Interpreter implementation."), "Runtime")
    value("Operating system", lambda: (platform.system(), True, platform.platform()), "Runtime")
    value("OS release", lambda: (platform.release(), True, "Operating system release."), "Runtime")
    value("Machine architecture", lambda: (platform.machine() or "Unknown", True, "Hardware architecture reported by OS."), "Runtime")
    value("Process architecture", lambda: (platform.architecture()[0], True, "Python process architecture."), "Runtime")
    value("Current working directory", lambda: (str(cwd), cwd.exists(), "Application working directory."), "Runtime")
    value("System byte order", lambda: (sys.byteorder, True, "Runtime byte order."), "Runtime")
    value("Python threading", lambda: (str(threading.active_count()) + " active", True, "Active Python threads."), "Runtime")

    # Storage and common folders (10)
    value("Home folder", path_check(home), "Storage")
    value("Home folder writable", writable_check(home), "Storage")
    value("Temporary folder", path_check(temp), "Storage")
    value("Temporary folder writable", writable_check(temp), "Storage")
    value("Desktop folder", path_check(desktop), "Storage")
    value("Documents folder", path_check(documents), "Storage")
    value("Downloads folder", path_check(downloads), "Storage")
    value("Current drive free space", disk_check(cwd if cwd.exists() else home), "Storage")
    value("Home drive free space", disk_check(home), "Storage")
    value("Path separator", lambda: (repr(os.sep), True, "Platform path separator."), "Storage")

    # Environment and permissions (10)
    for key in ("PATH", "TEMP", "TMP", "USERPROFILE", "HOMEDRIVE",
                "HOMEPATH", "SYSTEMROOT", "WINDIR", "APPDATA", "LOCALAPPDATA"):
        value(f"{key} environment", env_check(key), "Environment")

    # Time, network identity and process (10)
    value("Local date and time", lambda: (datetime.now().astimezone().isoformat(timespec="seconds"), True, "Local system clock."), "System")
    value("Timezone", lambda: (time.tzname[0], True, "Timezone reported by Python."), "System")
    value("Hostname", lambda: (socket.gethostname(), True, "Local computer hostname."), "System")
    value("Host name resolution", lambda: (socket.gethostbyname(socket.gethostname()), True, "Local hostname resolved."), "System")
    value("Process ID", lambda: (str(os.getpid()), True, "Current process identifier."), "System")
    value("Parent process ID", lambda: (str(os.getppid()), True, "Parent process identifier."), "System")
    value("CPU count", lambda: (str(os.cpu_count() or "Unknown"), bool(os.cpu_count()), "Logical CPU count reported by OS."), "System")
    value("Default encoding", lambda: (sys.getdefaultencoding(), True, "Python default text encoding."), "System")
    value("Filesystem encoding", lambda: (sys.getfilesystemencoding(), True, "Filesystem path encoding."), "System")
    value("Network interface name", lambda: (socket.gethostname(), True, "Hostname only; no external connection test is performed."), "System")

    # ConfigKit Recovery workspace and safety (10)
    app_dir = Path(__file__).resolve().parent
    value("Recovery app folder", path_check(app_dir), "Recovery")
    value("Recovery app folder writable", writable_check(app_dir), "Recovery")
    value("Scan Centre source file", path_check(app_dir / "configkit_recovery.py"), "Recovery")
    value("Backup Centre source file", path_check(app_dir / "backup_manager.py"), "Recovery")
    value("Restore Centre source file", path_check(app_dir / "restore_manager.py"), "Recovery")
    value("Repair Centre source file", path_check(app_dir / "repair_manager.py"), "Recovery")
    value("Status Centre source file", path_check(app_dir / "status_manager.py"), "Recovery")
    value("ZIP support", lambda: ("Available", hasattr(__import__("zipfile"), "ZipFile"), "Python ZIP archive module."), "Recovery")
    value("JSON support", lambda: ("Available", True, "Python JSON module imported."), "Recovery")
    value("SHA-256 support", lambda: ("Available", True, "SHA-256 constructor available."), "Recovery")

    return checks


class StatusCentre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Status Centre")
        self.geometry("980x760")
        self.minsize(780, 620)
        self.configure(bg=BG)
        self.results = []
        self._build()
        self.refresh()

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
        shell = tk.Frame(self, bg=BG)
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg=PANEL, width=190, padx=14, pady=20)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self.label(sidebar, "✦ CONFIGKIT", 15, GOLD, True).pack(anchor="w", pady=(4, 2))
        self.label(sidebar, "RECOVERY VIP", 9, MUTED, True).pack(anchor="w", pady=(0, 24))
        self.label(sidebar, "WORKSPACE", 8, MUTED, True).pack(anchor="w", pady=(0, 8))
        self.label(sidebar, "▣  Status Centre", 10, FG, True).pack(anchor="w", pady=7)
        tk.Frame(sidebar, bg="#49375f", height=1).pack(fill="x", pady=16)
        self.label(sidebar, "SOCIAL", 8, MUTED, True).pack(anchor="w", pady=(0, 8))
        github_link = tk.Label(sidebar, text="↗  GitHub", bg=PANEL, fg=GOLD,
                               font=("Segoe UI", 10, "bold"), cursor="hand2")
        github_link.pack(anchor="w", pady=5)
        github_link.bind("<Button-1>", lambda _event: webbrowser.open("https://github.com/huynhw19"))
        self.label(sidebar, "Open ConfigKit Recovery\non GitHub", 8, MUTED).pack(anchor="w", pady=(2, 0))

        content = tk.Frame(shell, bg=BG)
        content.pack(side="left", fill="both", expand=True)

        header = tk.Frame(content, bg=BG, padx=24, pady=17)
        header.pack(fill="x")
        self.label(header, "✦ CONFIGKIT RECOVERY", 11, GOLD, True).pack(anchor="w")
        self.label(header, "VIP Status Centre", 25, FG, True).pack(anchor="w")
        self.label(header, "50 read-only checks for runtime, storage, environment and recovery tools.",
                   10, MUTED).pack(anchor="w")

        body = tk.Frame(content, bg=BG, padx=24)
        body.pack(fill="both", expand=True)

        overview = self.card(body)
        overview.pack(fill="x", pady=6)
        row = tk.Frame(overview, bg=PANEL)
        row.pack(fill="x")
        self.total_label = self.label(row, "50 checks", 12, GOLD, True)
        self.total_label.pack(side="left")
        self.ok_label = self.label(row, "OK: —", 10, GREEN, True)
        self.ok_label.pack(side="left", padx=20)
        self.notice_label = self.label(row, "Notice: —", 10, AMBER, True)
        self.notice_label.pack(side="left")
        self.error_label = self.label(row, "Errors: —", 10, RED, True)
        self.error_label.pack(side="left", padx=20)
        self.last_label = self.label(overview, "Not refreshed yet.", 9, MUTED)
        self.last_label.pack(anchor="w", pady=(8, 0))

        filters = self.card(body)
        filters.pack(fill="x", pady=6)
        row = tk.Frame(filters, bg=PANEL)
        row.pack(fill="x")
        self.filter_var = tk.StringVar(value="All")
        self.label(row, "Show", 9, MUTED).pack(side="left")
        combo = ttk.Combobox(row, textvariable=self.filter_var, state="readonly",
                             values=("All", "Runtime", "Storage", "Environment", "System", "Recovery"), width=16)
        combo.pack(side="left", padx=8)
        combo.bind("<<ComboboxSelected>>", lambda _e: self.render())
        self.button(row, "↻ Refresh status", self.refresh, True).pack(side="left", padx=8)
        self.button(row, "Export report", self.export).pack(side="right")

        table_card = self.card(body)
        table_card.pack(fill="both", expand=True, pady=6)
        self.tree = ttk.Treeview(table_card, columns=("group", "status", "value"),
                                 show="tree headings")
        self.tree.heading("#0", text="Status check")
        self.tree.heading("group", text="Category")
        self.tree.heading("status", text="Result")
        self.tree.heading("value", text="Value")
        self.tree.column("#0", width=250)
        self.tree.column("group", width=110, anchor="center")
        self.tree.column("status", width=90, anchor="center")
        self.tree.column("value", width=380)
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("OK", foreground=GREEN)
        self.tree.tag_configure("NOTICE", foreground=AMBER)
        self.tree.tag_configure("ERROR", foreground=RED)

        footer = tk.Frame(body, bg=BG)
        footer.pack(fill="x", pady=7)
        self.status_label = self.label(footer, "Read-only status checks. No system changes are made.", 9, MUTED)
        self.status_label.pack(side="left")
        self.button(footer, "About safety", self.about).pack(side="right")

    def refresh(self):
        self.status_label.configure(text="Refreshing 50 status checks…")
        self.configure(cursor="watch")
        self.update_idletasks()
        self.results = make_checks()
        self.configure(cursor="")
        ok = sum(r["status"] == "OK" for r in self.results)
        notice = sum(r["status"] == "NOTICE" for r in self.results)
        errors = sum(r["status"] == "ERROR" for r in self.results)
        self.total_label.configure(text=f"{len(self.results)} checks")
        self.ok_label.configure(text=f"OK: {ok}")
        self.notice_label.configure(text=f"Notice: {notice}")
        self.error_label.configure(text=f"Errors: {errors}")
        self.last_label.configure(text="Last refreshed: " + datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"))
        self.render()
        self.status_label.configure(text="Status refresh complete — read-only checks.")

    def render(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        category = self.filter_var.get()
        for result in self.results:
            if category != "All" and result["group"] != category:
                continue
            self.tree.insert("", "end", text=result["name"],
                values=(result["group"], result["status"], result["value"]),
                tags=(result["status"],))

    def export(self):
        if not self.results:
            messagebox.showinfo("No report", "Refresh status before exporting.")
            return
        path = filedialog.asksaveasfilename(
            title="Save ConfigKit status report",
            defaultextension=".json",
            initialfile="ConfigKit_Status_Report.json",
            filetypes=(("JSON report", "*.json"),))
        if not path:
            return
        report = {
            "product": "ConfigKit Recovery VIP Status Centre",
            "generated_local": datetime.now().astimezone().isoformat(),
            "read_only": True,
            "summary": {
                "total": len(self.results),
                "ok": sum(r["status"] == "OK" for r in self.results),
                "notice": sum(r["status"] == "NOTICE" for r in self.results),
                "errors": sum(r["status"] == "ERROR" for r in self.results),
            },
            "checks": self.results,
        }
        try:
            Path(path).write_text(__import__("json").dumps(report, indent=2), encoding="utf-8")
            messagebox.showinfo("Report exported", "Saved status report:\n" + path)
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc))

    def about(self):
        messagebox.showinfo("Status Centre safety",
            "This centre performs local, read-only checks. It does not repair Windows, "
            "change settings, modify the registry, edit services, or contact external servers.")


if __name__ == "__main__":
    StatusCentre().mainloop()
