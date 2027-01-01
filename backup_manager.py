"""ConfigKit Recovery VIP Backup Centre — Python 3.10+, Windows/Tkinter.
Creates timestamped ZIP backups; original source files are never modified or deleted.
"""
from __future__ import annotations
import fnmatch, hashlib, json, os, queue, threading, zipfile
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

BG, PANEL, GOLD, PURPLE, FG, MUTED = "#100d20", "#1b1630", "#f5c96a", "#9b7bff", "#f5f1ff", "#b9b0d1"

class Cancelled(Exception): pass

def hidden(p):
    try: return p.name.startswith(".") or bool(getattr(p.stat(follow_symlinks=False), "st_file_attributes", 0) & 2)
    except OSError: return p.name.startswith(".")

def unsafe_link(p):
    try: return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & 0x400)
    except OSError: return True

def digest_file(p, stop):
    h = hashlib.sha256()
    with p.open("rb") as f:
        while True:
            if stop.is_set(): raise Cancelled()
            b = f.read(1024 * 1024)
            if not b: break
            h.update(b)
    return h.hexdigest()

def make_backup(source, dest, compression, include_hidden, empty_dirs, patterns, checksums, verify, stop, notify):
    source, dest = source.resolve(), dest.resolve()
    if not source.is_dir(): raise ValueError("Source folder does not exist.")
    if dest == source or source in dest.parents: raise ValueError("Backup destination must be outside the source folder.")
    dest.mkdir(parents=True, exist_ok=True)
    files, folders, skipped = [], [], 0
    for root, dirs, names in os.walk(source, followlinks=False):
        if stop.is_set(): raise Cancelled()
        rp = Path(root); kept = []
        for name in dirs:
            p = rp / name; rel = p.relative_to(source).as_posix()
            if unsafe_link(p) or (not include_hidden and hidden(p)) or any(fnmatch.fnmatch(rel, x) for x in patterns):
                skipped += 1
            else: kept.append(name)
        dirs[:] = kept
        added = 0
        for name in names:
            p = rp / name; rel = p.relative_to(source).as_posix()
            if unsafe_link(p) or (not include_hidden and hidden(p)) or any(fnmatch.fnmatch(rel, x) for x in patterns):
                skipped += 1; continue
            try:
                if p.is_file(): files.append(p); added += 1
            except OSError: skipped += 1
        if empty_dirs and not added and not dirs: folders.append(rp)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive = dest / f"ConfigKit_Backup_{source.name}_{stamp}.zip"
    n = 1
    while archive.exists():
        archive = dest / f"ConfigKit_Backup_{source.name}_{stamp}_{n}.zip"; n += 1
    temp = archive.with_suffix(".zip.partial")
    manifest = {"product":"ConfigKit Recovery","created":datetime.now().astimezone().isoformat(),
                "source":str(source),"files":[],"empty_folders":len(folders),"skipped":skipped,
                "checksum":"SHA-256" if checksums else None}
    total = max(1, len(files) + len(folders)); done = 0
    try:
        with zipfile.ZipFile(temp, "w", compression=compression, allowZip64=True) as z:
            for folder in folders:
                if stop.is_set(): raise Cancelled()
                z.writestr(folder.relative_to(source).as_posix().rstrip("/") + "/", "")
                done += 1; notify(done, total, "Adding empty folder")
            for p in files:
                if stop.is_set(): raise Cancelled()
                rel = p.relative_to(source).as_posix()
                try:
                    st = p.stat(); sha = digest_file(p, stop) if checksums else None
                    z.write(p, rel)
                    manifest["files"].append({"path":rel,"size":st.st_size,"sha256":sha})
                except Cancelled: raise
                except OSError as e: manifest["files"].append({"path":rel,"error":str(e)}); manifest["skipped"] += 1
                done += 1; notify(done, total, "Backing up " + rel)
            z.writestr("configkit_backup_manifest.json", json.dumps(manifest, indent=2))
        if stop.is_set(): raise Cancelled()
        if verify:
            notify(total, total, "Checking archive integrity…")
            with zipfile.ZipFile(temp) as z:
                bad = z.testzip()
                if bad: raise zipfile.BadZipFile("Integrity check failed: " + bad)
        temp.replace(archive)
        return archive
    except Exception:
        try: temp.unlink(missing_ok=True)
        except OSError: pass
        raise

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ConfigKit Recovery — VIP Backup Centre")
        self.geometry("820x670"); self.minsize(700,580); self.configure(bg=BG)
        self.events=queue.Queue(); self.stop=threading.Event(); self.worker=None
        self.src=tk.StringVar(); self.dst=tk.StringVar()
        self.comp=tk.StringVar(value="Balanced")
        self.hidden=tk.BooleanVar(value=True); self.empty=tk.BooleanVar(value=True)
        self.hash=tk.BooleanVar(value=True); self.verify=tk.BooleanVar(value=True)
        self.excludes=tk.StringVar(value="*.tmp;*.log;__pycache__")
        self.build(); self.after(100,self.poll)

    def label(self,parent,text,size=10,color=FG,bold=False):
        return tk.Label(parent,text=text,bg=parent.cget("bg"),fg=color,font=("Segoe UI",size,"bold" if bold else "normal"))
    def card(self,parent):
        return tk.Frame(parent,bg=PANEL,padx=15,pady=12,highlightbackground="#49375f",highlightthickness=1)
    def button(self,parent,text,cmd,primary=False):
        return tk.Button(parent,text=text,command=cmd,relief="flat",bg=GOLD if primary else "#33294d",
            fg="#241a31" if primary else FG,activebackground=PURPLE,activeforeground="white",
            font=("Segoe UI",10,"bold"),padx=13,pady=8,cursor="hand2")
    def build(self):
        head=tk.Frame(self,bg=BG,padx=24,pady=17); head.pack(fill="x")
        self.label(head,"✦ CONFIGKIT RECOVERY",11,GOLD,True).pack(anchor="w")
        self.label(head,"VIP Backup Centre",25,FG,True).pack(anchor="w")
        self.label(head,"Safe, timestamped backups with integrity checks.",10,MUTED).pack(anchor="w")
        body=tk.Frame(self,bg=BG,padx=24); body.pack(fill="both",expand=True)
        c=self.card(body); c.pack(fill="x",pady=6)
        self.label(c,"01  BACKUP LOCATIONS",10,GOLD,True).pack(anchor="w",pady=(0,8))
        self.pathrow(c,"Source folder",self.src,self.pick_src); self.pathrow(c,"Backup destination",self.dst,self.pick_dst)
        c=self.card(body); c.pack(fill="x",pady=6)
        self.label(c,"02  VIP BACKUP SETTINGS",10,GOLD,True).pack(anchor="w")
        row=tk.Frame(c,bg=PANEL); row.pack(fill="x",pady=5)
        self.label(row,"Compression",10,MUTED).pack(side="left")
        ttk.Combobox(row,textvariable=self.comp,state="readonly",values=("Fastest","Balanced","Maximum"),width=14).pack(side="left",padx=9)
        for text,var in (("Include hidden files",self.hidden),("Preserve empty folders",self.empty),
                         ("Create SHA-256 checksums",self.hash),("Verify ZIP integrity",self.verify)):
            tk.Checkbutton(c,text=text,variable=var,bg=PANEL,fg=FG,selectcolor="#302747",
                activebackground=PANEL,activeforeground=FG).pack(anchor="w")
        self.label(c,"Exclude patterns (semicolon-separated)",9,MUTED).pack(anchor="w",pady=(6,2))
        tk.Entry(c,textvariable=self.excludes,bg="#2a2340",fg=FG,insertbackground=FG,relief="flat").pack(fill="x",ipady=6)
        c=self.card(body); c.pack(fill="x",pady=6)
        self.status=self.label(c,"Ready — select your folders.",10,MUTED); self.status.pack(anchor="w")
        self.bar=ttk.Progressbar(c,mode="determinate",maximum=100); self.bar.pack(fill="x",pady=8)
        self.log=tk.Text(c,height=4,bg="#130f22",fg="#ded7f1",relief="flat",font=("Consolas",9),state="disabled"); self.log.pack(fill="x")
        row=tk.Frame(body,bg=BG); row.pack(fill="x",pady=8)
        self.start=self.button(row,"✦ Create VIP Backup",self.begin,True); self.start.pack(side="left")
        self.button(row,"Cancel",self.cancel).pack(side="left",padx=8)
        self.button(row,"Open destination",self.open_dest).pack(side="right")
        self.label(body,"Source files are copied into a new archive; originals are not changed or deleted.",9,"#75dfad").pack(anchor="w")

    def pathrow(self,parent,title,var,cmd):
        self.label(parent,title,9,MUTED).pack(anchor="w")
        row=tk.Frame(parent,bg=PANEL); row.pack(fill="x",pady=(2,5))
        tk.Entry(row,textvariable=var,bg="#2a2340",fg=FG,insertbackground=FG,relief="flat").pack(side="left",fill="x",expand=True,ipady=6)
        self.button(row,"Browse",cmd).pack(side="left",padx=(7,0))
    def pick_src(self):
        p=filedialog.askdirectory()
        if p: self.src.set(p); self.dst.set(self.dst.get() or str(Path.home()/"ConfigKit Backups"))
    def pick_dst(self):
        p=filedialog.askdirectory()
        if p: self.dst.set(p)
    def logline(self,s):
        self.log.configure(state="normal"); self.log.insert("end",s+"\n"); self.log.see("end"); self.log.configure(state="disabled")
    def begin(self):
        if self.worker and self.worker.is_alive(): return
        if not self.src.get() or not self.dst.get():
            messagebox.showinfo("Choose folders","Select a source folder and destination."); return
        levels={"Fastest":zipfile.ZIP_STORED,"Balanced":zipfile.ZIP_DEFLATED,"Maximum":zipfile.ZIP_LZMA}
        opts=(Path(self.src.get()),Path(self.dst.get()),levels[self.comp.get()],self.hidden.get(),self.empty.get(),
              tuple(x.strip() for x in self.excludes.get().split(";") if x.strip()),self.hash.get(),self.verify.get())
        self.stop.clear(); self.start.configure(state="disabled"); self.bar["value"]=0
        self.logline("Starting backup…")
        self.worker=threading.Thread(target=self.run,args=(opts,),daemon=True); self.worker.start()
    def run(self,o):
        try:
            result=make_backup(*o,self.stop,lambda d,t,m:self.events.put(("progress",d,t,m)))
            self.events.put(("success",str(result)))
        except Cancelled: self.events.put(("cancel","Cancelled; incomplete archive discarded."))
        except Exception as e: self.events.put(("error",str(e)))
    def cancel(self):
        if self.worker and self.worker.is_alive(): self.stop.set(); self.status.configure(text="Cancelling safely…")
    def poll(self):
        try:
            while True:
                kind,*data=self.events.get_nowait()
                if kind=="progress":
                    d,t,msg=data; self.bar["value"]=d/t*100; self.status.configure(text=msg); self.logline(msg)
                else:
                    self.start.configure(state="normal"); self.status.configure(text=data[0]); self.logline(data[0])
                    if kind=="success": self.bar["value"]=100; messagebox.showinfo("Backup complete","Backup saved:\n"+data[0])
                    elif kind=="error": messagebox.showerror("Backup failed",data[0])
        except queue.Empty: pass
        self.after(100,self.poll)
    def open_dest(self):
        p=self.dst.get()
        if not p or not Path(p).is_dir(): messagebox.showinfo("Destination","Choose an existing destination folder."); return
        try: os.startfile(p)
        except Exception as e: messagebox.showerror("Open folder",str(e))

if __name__=="__main__": App().mainloop()
