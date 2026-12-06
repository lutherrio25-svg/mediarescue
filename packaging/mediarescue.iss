; Inno Setup script for the Windows build.
;
; The end goal is one file a non-technical person can double-click: mediarescue-<version>-setup.exe.
; It installs to Program Files (one UAC prompt, machine-wide -- where a Windows program is expected
; to live), puts ffmpeg beside the exe, and creates Start Menu shortcuts. Only the *window* build
; ships: a program called from Explorer must not flash a console at someone who has never opened
; one, and the console build belongs to scripts and CI, not to someone's Start Menu.
;
; Build: ISCC.exe /DAppVersion=0.15.2 packaging\mediarescue.iss   (from a dist-exe\mediarescue folder)

#define AppName "mediarescue"
#define AppPublisher "Star Corps bks"
#define AppExe "mediarescue-window.exe"
#define CliExe "mediarescue.exe"
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{E9BDBDB1-7653-5DE3-B0B3-508E8946DBBC}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppSupportURL=https://github.com/lutherrio25-svg/mediarescue/issues
; Machine-wide on principle: a program belongs in Program Files, and one UAC prompt at install
; time beats an app that lives invisibly inside a user profile. {autopf} resolves to
; "C:\Program Files" on x64 (ArchitecturesInstallIn64BitMode below).
DefaultDirName={autopf}\mediarescue
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
; Where the built installer lands. The owner collects every installer in D:\Downloads so nothing
; stays scattered, so that is the default here; CI passes /O with its own path (build-exe.yml)
; and keeps picking the file up from dist-setup.
OutputDir=D:\Downloads
OutputBaseFilename={#AppName}-{#AppVersion}-setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; The icon file is what Windows shows in the wizard, in Add/Remove Programs and on the setup.exe
; itself. Without it both fall back to the Inno Setup default and the product looks unfinished.
SetupIconFile=mediarescue.ico
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#AppExe}
ChangesEnvironment=no

[Files]
; The installer ships the window build only: the console exe is a repo/CI tool (acceptance runs,
; scripts), and a program that opens from the Start Menu has no business dropping a terminal app
; on someone's machine. Excluded here, still built by the spec and still in the pip wheel.
Source: "..\dist-exe\mediarescue\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "mediarescue.exe"
; The licences are also copied somewhere a person can actually find them without opening
; _internal: the MIT text this project is under, and the LGPL text the bundled ffmpeg carries.
Source: "..\LICENSE"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.md"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs

[InstallDelete]
; 0.13.0 shipped two static ffmpeg binaries (336 MB) and an older Python runtime; the shared ffmpeg
; build replaced them, and Inno would otherwise leave ~360 MB of orphans behind forever on upgrade.
; Wiping _internal before copying is the honest way to make an onedir upgrade equal a clean install.
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\{#AppExe}"; Description: "Open {#AppName} now"; Flags: postinstall nowait skipifsilent
