; Inno Setup script for the recovery tool. Build with: iscc installer\recovery.iss
#ifndef AppVersion
#define AppVersion "0.2.0"
#endif

[Setup]
AppId={{6F1D3B52-8C0A-4E7B-9A21-3D5C7E4B1A02}
AppName=BiasharaDesk Recovery
AppVersion={#AppVersion}
AppPublisher=BiasharaDesk
DefaultDirName={autopf}\BiasharaDesk Recovery
DefaultGroupName=BiasharaDesk
OutputBaseFilename=BiasharaDeskRecovery_Setup
OutputDir=Output
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\BiasharaDeskRecovery.exe
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\dist\BiasharaDeskRecovery\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\BiasharaDesk Recovery"; Filename: "{app}\BiasharaDeskRecovery.exe"
