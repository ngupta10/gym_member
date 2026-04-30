; Inno Setup 6 script — builds LuwangFitness_Setup.exe
; 1. On Windows, run build_windows.bat first (creates ..\dist\LuwangFitness\)
; 2. Install Inno Setup: https://jrsoftware.org/isdl.php
; 3. Run: "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\LuwangFitness.iss
;    Or double-click compile from Inno Setup Compiler after opening this file.

#define MyAppName "Luwang Fitness"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Luwang Fitness"
#define MyAppExeName "LuwangFitness.exe"

[Setup]
AppId={{8F4E2B1A-9C3D-4E5F-A6B7-8D9E0F1A2B3C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\installer_output
OutputBaseFilename=LuwangFitness_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "..\dist\LuwangFitness\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
