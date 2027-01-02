#define MyAppName "ConfigKit Recovery VIP"
#define MyAppVersion "1.1.0"
#define MyAppPublisher "ConfigKit"
#define MyAppURL "https://huynhw19.github.io"
#define MyRepoURL "https://github.com/huynhw19/Configkit-recovery-"

[Setup]
AppId={{A8C2B9B0-7C43-4D88-9B4D-202700010001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyRepoURL}
AppUpdatesURL={#MyRepoURL}
DefaultDirName={localappdata}\Programs\ConfigKit Recovery VIP
DefaultGroupName=ConfigKit Recovery VIP
DisableProgramGroupPage=yes
OutputDir=..\installer-output
OutputBaseFilename=ConfigKit-Recovery-VIP-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
UninstallDisplayName=ConfigKit Recovery VIP
UninstallDisplayIcon={app}\ConfigKitRecovery.exe
ArchitecturesInstallIn64BitMode=x64
ArchitecturesAllowed=x64
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a VIP desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\ConfigKitRecovery.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\ConfigKit Recovery VIP"; Filename: "{app}\ConfigKitRecovery.exe"; WorkingDir: "{app}"
Name: "{group}\About ConfigKit Recovery"; Filename: "https://huynhw19.github.io"
Name: "{group}\GitHub Project"; Filename: "https://github.com/huynhw19/Configkit-recovery-"
Name: "{commondesktop}\ConfigKit Recovery VIP"; Filename: "{app}\ConfigKitRecovery.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\ConfigKitRecovery.exe"; Description: "Launch ConfigKit Recovery VIP"; Flags: postinstall nowait skipifsilent
Filename: "https://huynhw19.github.io"; Description: "Visit the ConfigKit website"; Flags: postinstall shellexec skipifsilent unchecked

[Messages]
WelcomeLabel1=Welcome to [name] VIP Setup!
WelcomeLabel2=Your friendly ConfigKit Recovery setup wizard is ready.\n\nNo separate Python installation is required.\n\nTip: Keep important backups on a separate, healthy drive.\n\nWebsite: https://huynhw19.github.io\nGitHub: https://github.com/huynhw19/Configkit-recovery-
FinishedLabel=ConfigKit Recovery VIP has been installed. You can launch it now or visit the ConfigKit website for more information.
