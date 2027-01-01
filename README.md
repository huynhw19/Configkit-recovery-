# 🌈 ConfigKit Recovery VIP

### Your friendly home for backup, restore, archive recovery and useful diagnostics

Welcome to **ConfigKit Recovery VIP**! 💜

ConfigKit Recovery is a Windows-focused desktop utility project designed to make common file-backup and archive-recovery tasks feel clearer, friendlier and less intimidating. It brings a collection of focused centres together under one colourful launcher, with helpful explanations, progress information and confirmation steps.

> **Our promise:** helpful tools, clear choices, friendly guidance and respect for your original files.

🌐 **Website:** https://huynhw19.github.io  
💻 **GitHub project:** https://github.com/huynhw19/Configkit-recovery-  
📚 **Build instructions:** [installer/BUILD.md](installer/BUILD.md)  
🧰 **Windows installer source:** [installer/ConfigKitRecovery.iss](installer/ConfigKitRecovery.iss)

---

## ✨ Welcome to ConfigKit Recovery VIP

This project is built around a simple idea: recovery and maintenance utilities should explain what they are doing. You should be able to understand the task, choose where outputs go, and see useful information before proceeding.

The VIP experience aims for:
- 💜 Friendly, colourful ConfigKit styling.
- 🌈 Clear centre names and approachable descriptions.
- 🧭 A central Status Centre launcher.
- 📋 Progress, summaries and reports where supported.
- 🛡️ Confirmation steps for important actions.
- 🔗 Easy access to the ConfigKit website and GitHub project.
- 📦 Separate backup archives rather than silently replacing source files.

## 🏠 The Status Centre

The Status Centre is the main launcher for the desktop tools. It provides access to the available centres, project information and useful links.

Current centre modules include:

| Centre | What it does |
|---|---|
| **Scan Centre** | Performs read-only file and folder metadata scans, with quick, full and custom scan modes. |
| **Backup Centre** | Creates timestamped ZIP backups, supports compression choices and exclusions, and can include a manifest and SHA-256 checksums. |
| **Restore Centre** | Previews ZIP contents and restores selected archive contents into a chosen destination, with safety checks and conflict handling. |
| **Repair Centre** | Inspects ZIP archives and attempts to recover readable entries into a separate output archive. It is an archive-recovery utility, not a Windows system repair tool. |
| **Error Log Centre** | Stores and reviews ConfigKit Recovery diagnostic entries, with filtering, search and export. |
| **Reset Centre** | Offers confirmed reset options for ConfigKit-managed application data. |
| **Disk Manager** | Shows read-only storage and drive information and can prepare diagnostic reports. |
| **Settings Centre** | Provides local appearance, confirmation, scan, backup, restore, diagnostics and task preferences. |
| **About Centre** | Explains the project, lists centres and provides project links and safety notes. |
| **Task Manager** | Lets you add, edit, complete, reopen and delete your local ConfigKit tasks. |

**A note about the current structure:** the centres are launched as separate windows from the Status Centre. They are individual modules, not one single embedded screen.

## 💾 Backup Centre

Keep a separate copy of important files in a ZIP archive. Supported options include:
- Choose a source folder and a destination.
- Select Fastest, Balanced or Maximum compression.
- Include hidden files when desired.
- Preserve empty folders.
- Apply exclusion patterns.
- Create a JSON manifest.
- Calculate SHA-256 checksums.
- Show progress and support cancellation.
- Avoid overwriting an existing backup by creating a uniquely named archive.
- Handle large ZIP archives with ZIP64 support.

Backup reads the files selected for inclusion so it can copy their contents into the archive. It is designed to leave the original source files in place.

**Friendly tip:** keep important backups on a separate, healthy storage device. A backup stored only beside the original files may not help if that device fails.

## ♻️ Restore Centre

Restore Centre helps you inspect a ZIP archive before extracting it. It includes:
- Archive selection and integrity checks.
- File and folder previews.
- File counts and size information.
- Manifest detection.
- Checks against unsafe archive paths.
- Protection against path traversal and absolute-path entries.
- Symlink entry blocking.
- Conflict handling that can rename or skip existing files.
- Progress information and cancellation.
- A JSON restore report.

Restore writes into the destination you choose. Existing destination files are not silently overwritten by the restore workflow.

**Friendly tip:** choose a new, empty destination folder when you want to inspect restored files safely before moving anything into your usual folders.

## 🧩 Repair Centre

Repair Centre focuses on ZIP archive inspection and recovery:
- Validate ZIP archives and inspect entries.
- Run integrity checks and report CRC problems.
- Identify missing or invalid manifest information.
- Rebuild a manifest when possible.
- Filter unsafe archive paths and symlink entries.
- Recover readable entries into a new archive.
- Skip entries that cannot be read.
- Preserve recoverable empty folders.
- Report results in JSON.
- Show progress and support cancellation.

Repair Centre creates a separate output archive and is designed not to overwrite the source archive. It does **not** repair Windows, disks, partitions, boot records or hardware.

## 🔎 Scan Centre

Scan Centre is a read-only metadata scanner. It can:
- Run quick, full and custom scans.
- Count files and folders.
- Estimate total file size.
- Identify large files.
- List recently modified files.
- Report access or permission warnings.
- Support cancellation.

The scanner does not open file contents or modify, move, delete or repair scanned files.

## 📋 Other helpful centres

### Error Log Centre
Keep ConfigKit Recovery diagnostic entries in a local log, filter by severity, search, inspect details, copy entries and export filtered logs.

### Reset Centre
Manage selected ConfigKit-owned application data with confirmation steps and a pre-reset snapshot. Reset options are limited to data managed by this application.

### Disk Manager
Review drive capacity, used and free space, usage percentage and accessibility. It can create diagnostic summaries and recovery-preparation reports. Its disk information features are read-only.

### Settings Centre
Choose from available themes such as VIP Purple & Gold, Midnight, Ocean Blue and Rainbow. Configure window and font preferences, confirmations, warnings and centre-specific preferences.

### Task Manager
Keep a small local task list. Add and edit tasks, mark them complete, reopen them or delete them.

### About Centre
Find project information, safety notes, a directory of centres and links to ConfigKit online.

## 🪟 ConfigKit Recovery VIP Windows Installer

The project includes an Inno Setup installer definition and an automated Windows build workflow.

The installer is designed to provide:
- A ConfigKit VIP-branded setup wizard.
- Friendly welcome and finish messages.
- Links to the ConfigKit website and GitHub project.
- Start Menu shortcuts.
- An optional desktop shortcut.
- An optional launch after installation.
- An optional website visit after installation.
- An uninstall process that intentionally preserves user-created backup, report, snapshot and JSON data files.

### Important installation information

The setup executable installs the Python application files; it is **not currently a self-contained application bundle with Python embedded**.

- Windows 64-bit is targeted by the installer configuration.
- Python 3.10 or later is required to run the application.
- The installer is compiled using Inno Setup on a Windows build runner.
- The GitHub Actions workflow uploads a downloadable build artifact and, for push-triggered builds, publishes a prerelease asset after a successful compilation.

See [installer/README.md](installer/README.md) and [installer/BUILD.md](installer/BUILD.md) for build details.

**Please note:** a workflow run must finish successfully before a compiled `.exe` is available. A source `.iss` file is not itself the installer executable.

## 🛡️ Safety and data-care principles

ConfigKit Recovery is intended to help users understand and manage application-level file tasks. It is not a substitute for a professional data-recovery service or a tested backup strategy.

- Review source and destination paths before starting a task.
- Keep more than one copy of important files.
- Check that a backup archive can be opened before relying on it.
- Restore to a separate folder when practical.
- Do not assume that every damaged archive can be recovered.
- Avoid running recovery tools on storage that may be physically failing; consider professional help for irreplaceable data.
- The Reset Centre is limited to ConfigKit-managed application data.
- Disk Manager is diagnostic and read-only.
- The Repair Centre works with ZIP archives; it does not repair Windows system components.

The modules are designed with protective checks, but no software can guarantee that data will never be lost. Use the tools carefully and keep independent backups.

## 🧑‍💻 Requirements

- Windows 10 or later is recommended.
- 64-bit Windows for the configured installer.
- Python 3.10 or later to run the Python application modules.
- Inno Setup 6 to compile the installer manually.
- Internet access is needed only for visiting online project links or downloading build dependencies; the local centres do not require a ConfigKit API key.

## 🚀 Build the Windows installer

The automated build is defined in:

`.github/workflows/build-windows-installer.yml`

It runs on pushes affecting installer/application files and can also be started manually from the GitHub Actions page.

For manual compilation:
1. Install Inno Setup 6 on a Windows computer.
2. Open `installer/ConfigKitRecovery.iss` in Inno Setup Compiler.
3. Choose **Build → Compile**.
4. Find the generated setup executable in `installer-output`.

Read the [installer build guide](installer/README.md) before compiling.

## 📁 Project layout

```text
Configkit-recovery-/
├── status_manager.py
├── configkit_recovery.py
├── backup_manager.py
├── restore_manager.py
├── repair_manager.py
├── error_log_manager.py
├── reset_manager.py
├── disk_manager.py
├── settings_manager.py
├── about_manager.py
├── ConfigKitRecovery.bat
├── installer/
│   ├── ConfigKitRecovery.iss
│   ├── README.md
│   └── BUILD.md
└── .github/
    └── workflows/
        └── build-windows-installer.yml
```

## 🤝 Contributing

Ideas, bug reports and improvements are welcome! If you open an issue, please include:
- A clear description of what you expected.
- What happened instead.
- Which centre and feature were involved.
- The Windows and Python versions, if relevant.
- A small example that does not contain private files, passwords or personal information.

Please do not upload private backups, personal documents, API keys or other sensitive information to public issues.

## 📜 License

ConfigKit Recovery is released under the **MIT License**. You can read the full license in [LICENSE](LICENSE).

The license permits reuse and modification subject to its terms. The software is provided without warranty; review the license before redistributing it.

## 💜 Thank you for visiting!

Thanks for exploring ConfigKit Recovery VIP. Whether you are making a backup, checking an archive, preparing a restore or simply learning what each centre does, we hope the experience feels clear and friendly.

**ConfigKit — one place to create, learn, build and connect.**

🌐 [Visit ConfigKit](https://huynhw19.github.io) · 💻 [Explore the GitHub repository](https://github.com/huynhw19/Configkit-recovery-)
