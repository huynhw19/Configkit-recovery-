# ConfigKit Recovery VIP — Windows Installer

This folder contains the Inno Setup recipe for a friendly, branded Windows installer.

## What it installs
- ConfigKit Recovery Python centre modules (`.py` files).
- A friendly `ConfigKitRecovery.bat` launcher.
- Start Menu shortcuts for the app, ConfigKit website and GitHub project.
- An optional desktop shortcut.
- An optional post-install launch and website visit.

## Friendly installer touches
- VIP-branded product name and publisher details.
- Modern Inno Setup wizard.
- Clear launch shortcut and useful website/GitHub links.
- Launcher tips and a helpful Python download link if Python is missing.
- Uninstaller removes the installed application files but does not deliberately remove user-created backups, reports, snapshots or JSON app data.

## Requirements and build
1. Install Python 3.10 or newer on Windows. The app uses Tkinter, which is normally included with the standard Windows Python installer.
2. Install Inno Setup from its official website: https://jrsoftware.org/isinfo.php
3. Open `ConfigKitRecovery.iss` in Inno Setup Compiler.
4. Choose **Build → Compile**.
5. The setup executable is written to `installer-output\ConfigKit-Recovery-VIP-Setup.exe`.

This installer deploys the Python source modules and launches the Status Centre. It is not a self-contained EXE: Python 3.10+ must already be installed. The centre modules currently open in separate windows.

## Safety
The installer does not format disks, alter partitions, change Windows system settings, or install drivers. The app's own centre-specific safety limits still apply.

## Project links
- Website: https://huynhw19.github.io
- GitHub: https://github.com/huynhw19/Configkit-recovery-
