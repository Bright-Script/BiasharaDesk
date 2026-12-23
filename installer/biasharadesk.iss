; Inno Setup script for BiasharaDesk. Build with: iscc installer\biasharadesk.iss
#ifndef AppVersion
#define AppVersion "0.2.0"
#endif

[Setup]
AppId={{6F1D3B52-8C0A-4E7B-9A21-3D5C7E4B1A01}}
AppName=BiasharaDesk
AppVersion={#AppVersion}
AppPublisher=BiasharaDesk
DefaultDirName={autopf}\BiasharaDesk
DefaultGroupName=BiasharaDesk
OutputBaseFilename=BiasharaDesk_Setup
OutputDir=Output
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\BiasharaDesk.exe
Compression=lzma2
SolidCompression=yes
UninstallDisplayName=BiasharaDesk

[Files]
Source: "..\dist\BiasharaDesk\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

; Shop data lives here and is never removed by the uninstaller.
[Dirs]
Name: "{commonappdata}\BiasharaDesk"; Permissions: users-modify

[Icons]
Name: "{group}\BiasharaDesk"; Filename: "{app}\BiasharaDesk.exe"
Name: "{autodesktop}\BiasharaDesk"; Filename: "{app}\BiasharaDesk.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"

[Run]
Filename: "{app}\BiasharaDesk.exe"; Description: "Start BiasharaDesk"; Flags: nowait postinstall skipifsilent
