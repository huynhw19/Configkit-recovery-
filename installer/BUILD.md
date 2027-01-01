# ConfigKit Recovery VIP — Build status

The Windows setup executable is built by the GitHub Actions workflow:
`.github/workflows/build-windows-installer.yml`.

A push to the installer sources starts a Windows build. When successful:
- The workflow publishes `ConfigKit-Recovery-VIP-Setup.exe` as a GitHub prerelease asset.
- It also uploads the executable as a downloadable workflow artifact (retained for 30 days).

Project links:
- Website: https://huynhw19.github.io
- GitHub: https://github.com/huynhw19/Configkit-recovery-

The executable is not available until the Windows build finishes successfully.
