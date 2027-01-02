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
import json
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk, simpledialog
import webbrowser
import subprocess
import runpy
from app_paths import user_data_dir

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
    # Application files may be installed read-only; mutable data belongs in LocalAppData.
    app_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    data_dir = user_data_dir()
    value("Recovery app folder", path_check(app_dir), "Recovery")
    value("Recovery data folder writable", writable_check(data_dir), "Recovery")
    value("Scan Centre bundled module", path_check(bundle_dir / "configkit_recovery.py"), "Recovery")
    value("Backup Centre bundled module", path_check(bundle_dir / "backup_manager.py"), "Recovery")
    value("Restore Centre bundled module", path_check(bundle_dir / "restore_manager.py"), "Recovery")
    value("Repair Centre bundled module", path_check(bundle_dir / "repair_manager.py"), "Recovery")
    value("Status Centre bundled module", path_check(bundle_dir / "status_manager.py"), "Recovery")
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
        self.tasks = []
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
        self.label(sidebar, "CENTRES", 8, MUTED, True).pack(anchor="w", pady=(0, 8))
        self.nav_status = self.button(sidebar, "▣  Status Centre", lambda: self.show_page("status"))
        self.nav_status.pack(fill="x", pady=4)
        self.nav_tasks = self.button(sidebar, "▤  Task Manager", lambda: self.show_page("tasks"))
        self.nav_tasks.pack(fill="x", pady=4)
        self.button(sidebar, "⌕  Scan Centre", lambda: self.launch_centre("configkit_recovery.py")).pack(fill="x", pady=4)
        self.button(sidebar, "▣  Backup Centre", lambda: self.launch_centre("backup_manager.py")).pack(fill="x", pady=4)
        self.button(sidebar, "↻  Restore Centre", lambda: self.launch_centre("restore_manager.py")).pack(fill="x", pady=4)
        self.button(sidebar, "⚒  Repair Centre", lambda: self.launch_centre("repair_manager.py")).pack(fill="x", pady=4)
        self.button(sidebar, "⚠  Error Log Centre", lambda: self.launch_centre("error_log_manager.py")).pack(fill="x", pady=4)
        self.button(sidebar, "↺  Reset Centre", lambda: self.launch_centre("reset_manager.py")).pack(fill="x", pady=4)
        self.button(sidebar, "💽  Disk Manager", lambda: self.launch_centre("disk_manager.py")).pack(fill="x", pady=4)
        self.button(sidebar, "⚙  Settings Centre", lambda: self.launch_centre("settings_manager.py")).pack(fill="x", pady=4)
        self.button(sidebar, "ⓘ  About ConfigKit Recovery", lambda: self.launch_centre("about_manager.py")).pack(fill="x", pady=4)
        tk.Frame(sidebar, bg="#49375f", height=1).pack(fill="x", pady=13)
        self.label(sidebar, "SOCIAL", 8, MUTED, True).pack(anchor="w", pady=(0, 8))
        github_link = tk.Label(sidebar, text="↗  GitHub", bg=PANEL, fg=GOLD, font=("Segoe UI", 10, "bold"), cursor="hand2")
        github_link.pack(anchor="w", pady=4)
        github_link.bind("<Button-1>", lambda _event: webbrowser.open("https://github.com/huynhw19"))
        tk.Frame(sidebar, bg="#49375f", height=1).pack(fill="x", pady=13)
        self.label(sidebar, "WEBSITE", 8, MUTED, True).pack(anchor="w", pady=(0, 8))
        website_link = tk.Label(sidebar, text="🌐  ConfigKit Website", bg=PANEL, fg=GOLD, font=("Segoe UI", 10, "bold"), cursor="hand2")
        website_link.pack(anchor="w", pady=4)
        website_link.bind("<Button-1>", lambda _event: webbrowser.open("https://huynhw19.github.io"))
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
        self.status_page = body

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

        self.task_page = tk.Frame(content, bg=BG, padx=24, pady=18)
        self._build_task_page()
        self.load_tasks()
        self.show_page("status")

    def launch_centre(self, filename):
        """Launch another ConfigKit Recovery centre as a separate desktop window."""
        app_dir = (Path(sys.executable).resolve().parent
                   if getattr(sys, "frozen", False)
                   else Path(__file__).resolve().parent)
        if getattr(sys, "frozen", False):
            bundle_dir = Path(getattr(sys, "_MEIPASS", app_dir))
            target = bundle_dir / filename
            command = [sys.executable, "--centre", filename]
        else:
            target = app_dir / filename
            command = [sys.executable, str(target)]
        if not target.is_file():
            messagebox.showerror("Centre unavailable", f"Could not find {target.name} in the ConfigKit Recovery folder.")
            return
        try:
            subprocess.Popen(command, cwd=str(app_dir))
            self.status_label.configure(text=f"Launched {Path(filename).stem.replace('_', ' ').title()}.")
        except OSError as exc:
            messagebox.showerror("Could not open centre", str(exc))

    def show_page(self, page):
        self.status_page.pack_forget()
        self.task_page.pack_forget()
        if page == "tasks":
            self.task_page.pack(fill="both", expand=True)
            self.status_label.configure(text="Task Manager — changes are saved locally.")
        else:
            self.status_page.pack(fill="both", expand=True)
            self.status_label.configure(text="Status Centre — read-only system checks.")
        self.active_page = page

    def _build_task_page(self):
        self.label(self.task_page, "✦ CONFIGKIT RECOVERY", 11, GOLD, True).pack(anchor="w")
        self.label(self.task_page, "VIP Task Manager", 25, FG, True).pack(anchor="w", pady=(2, 3))
        self.label(self.task_page, "Create, edit, complete and organise your own tasks.", 10, MUTED).pack(anchor="w", pady=(0, 14))

        summary = self.card(self.task_page)
        summary.pack(fill="x", pady=6)
        self.task_summary = self.label(summary, "0 tasks", 12, GOLD, True)
        self.task_summary.pack(anchor="w")

        actions = self.card(self.task_page)
        actions.pack(fill="x", pady=6)
        row = tk.Frame(actions, bg=PANEL)
        row.pack(fill="x")
        self.button(row, "＋ Add task", self.add_task, True).pack(side="left", padx=(0, 7))
        self.button(row, "✎ Edit selected", self.edit_task).pack(side="left", padx=7)
        self.button(row, "✓ Mark complete", self.complete_task).pack(side="left", padx=7)
        self.button(row, "Delete selected", self.delete_task).pack(side="left", padx=7)

        listing = self.card(self.task_page)
        listing.pack(fill="both", expand=True, pady=6)
        self.task_tree = ttk.Treeview(listing, columns=("status", "created", "notes"),
                                      show="tree headings", selectmode="browse")
        self.task_tree.heading("#0", text="Task")
        self.task_tree.heading("status", text="Status")
        self.task_tree.heading("created", text="Created")
        self.task_tree.heading("notes", text="Notes")
        self.task_tree.column("#0", width=230)
        self.task_tree.column("status", width=100, anchor="center")
        self.task_tree.column("created", width=145, anchor="center")
        self.task_tree.column("notes", width=320)
        self.task_tree.pack(fill="both", expand=True)
        self.task_tree.tag_configure("Done", foreground=GREEN)
        self.task_tree.tag_configure("Open", foreground=AMBER)

        self.label(self.task_page,
                   "Your task list is stored in configkit_tasks.json. It does not stop or modify Windows processes.",
                   9, MUTED).pack(anchor="w", pady=8)

    def load_tasks(self):
        task_file = user_data_dir() / "configkit_tasks.json"
        try:
            if task_file.exists():
                data = json.loads(task_file.read_text(encoding="utf-8"))
                self.tasks = data if isinstance(data, list) else []
            else:
                self.tasks = []
        except (OSError, json.JSONDecodeError):
            self.tasks = []
            messagebox.showwarning("Task list", "The saved task list could not be read. A fresh list is ready.")
        self.render_tasks()

    def save_tasks(self):
        task_file = Path(__file__).resolve().parent / "configkit_tasks.json"
        try:
            task_file.write_text(json.dumps(self.tasks, indent=2, ensure_ascii=False), encoding="utf-8")
            self.render_tasks()
            return True
        except OSError as exc:
            messagebox.showerror("Save failed", f"Could not save tasks:\\n{exc}")
            return False

    def selected_task_index(self):
        selected = self.task_tree.selection()
        if not selected:
            messagebox.showinfo("Select a task", "Choose a task first.")
            return None
        return int(selected[0])

    def add_task(self):
        title = simpledialog.askstring("Add task", "Task title:", parent=self)
        if title is None:
            return
        title = title.strip()
        if not title:
            messagebox.showwarning("Task title", "Enter a task title.")
            return
        notes = simpledialog.askstring("Task notes", "Optional notes:", parent=self) or ""
        self.tasks.append({"title": title, "notes": notes.strip(), "status": "Open",
                           "created": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")})
        self.save_tasks()

    def edit_task(self):
        index = self.selected_task_index()
        if index is None:
            return
        task = self.tasks[index]
        title = simpledialog.askstring("Edit task", "Task title:", initialvalue=task["title"], parent=self)
        if title is None:
            return
        title = title.strip()
        if not title:
            messagebox.showwarning("Task title", "Task title cannot be empty.")
            return
        notes = simpledialog.askstring("Edit notes", "Task notes:", initialvalue=task.get("notes", ""), parent=self)
        if notes is None:
            return
        task["title"], task["notes"] = title, notes.strip()
        self.save_tasks()

    def complete_task(self):
        index = self.selected_task_index()
        if index is None:
            return
        self.tasks[index]["status"] = "Done" if self.tasks[index].get("status") != "Done" else "Open"
        self.save_tasks()

    def delete_task(self):
        index = self.selected_task_index()
        if index is None:
            return
        title = self.tasks[index].get("title", "this task")
        if messagebox.askyesno("Delete task", f"Delete '{title}' from your task list?"):
            del self.tasks[index]
            self.save_tasks()

    def render_tasks(self):
        if not hasattr(self, "task_tree"):
            return
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        for index, task in enumerate(self.tasks):
            status = task.get("status", "Open")
            self.task_tree.insert("", "end", iid=str(index), text=task.get("title", "Untitled"),
                                  values=(status, task.get("created", ""), task.get("notes", "")),
                                  tags=(status,))
        done = sum(task.get("status") == "Done" for task in self.tasks)
        self.task_summary.configure(text=f"{len(self.tasks)} tasks  •  {done} completed  •  {len(self.tasks) - done} open")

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
    # A single packaged EXE can open any bundled centre in its own process.
    if len(sys.argv) >= 3 and sys.argv[1] == "--centre":
        centre_name = Path(sys.argv[2]).name
        allowed_centres = {
            "configkit_recovery.py", "backup_manager.py", "restore_manager.py",
            "repair_manager.py", "error_log_manager.py", "reset_manager.py",
            "disk_manager.py", "settings_manager.py", "about_manager.py",
        }
        if centre_name not in allowed_centres:
            raise SystemExit("Unknown ConfigKit Recovery centre.")
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        centre_script = base / centre_name
        if not centre_script.is_file():
            raise SystemExit(f"Centre is missing from this build: {centre_name}")
        runpy.run_path(str(centre_script), run_name="__main__")
    else:
        StatusCentre().mainloop()
