# ConfigKit Recovery VIP — Windows Installer

This folder contains the Inno Setup recipe for the self-contained Windows installer.

## What it installs
- One bundled `ConfigKitRecovery.exe` containing the Status Centre and all bundled Recovery centres.
- Start Menu shortcuts for the app, ConfigKit website and GitHub project.
- An optional desktop shortcut.
- An optional post-install launch.

## Requirements
- 64-bit Windows.
- No separate Python installation is required. Python and the application runtime are bundled into the executable.

## Build
The GitHub Actions workflow `.github/workflows/build-windows-installer.yml` builds the single-file application with PyInstaller, then packages it with Inno Setup. The final setup file is written to `installer-output\\ConfigKit-Recovery-VIP-Setup.exe`.

## Data and permissions
The installer uses a per-user installation folder and does not request administrator access. Settings, tasks, logs and app-generated reports are stored under the current user's Local AppData folder, not inside the installed program directory. Uninstalling the application does not intentionally delete those user data files.

## Safety
The scanner is read-only. The application does not format disks, alter partitions, change Windows system settings, or install drivers. Review each centre's safety notices before using it.

## Project links
- Website: https://huynhw19.github.io
- GitHub: https://github.com/huynhw19/Configkit-recovery-
