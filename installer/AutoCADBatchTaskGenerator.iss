; Compile with Inno Setup 6+ (ISCC.exe):
;   ISCC installer\AutoCADBatchTaskGenerator.iss
#define MyAppName "AutoCAD Batch Task Generator"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "RenNew1"
#define MyAppURL "https://github.com/RenNew1/AutoCADBatchTaskGenerator"
#define MyBuildDir "..\dist\AutoCADBatchTaskGenerator"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\release
OutputBaseFilename=AutoCADBatchTaskGenerator-{#MyAppVersion}-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#MyBuildDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\AutoCADBatchGUI.exe"
Name: "{group}\Command line (doctor)"; Filename: "{app}\AutoCADBatchCLI.exe"; Parameters: "doctor"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\AutoCADBatchGUI.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\AutoCADBatchGUI.exe"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent