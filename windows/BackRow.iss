#ifndef StageDir
  #error StageDir is required. Run scripts/build.ps1 -Installer.
#endif

[Setup]
AppId=JRYCodes.BackRow
AppName=Back Row
AppVersion=0.1.0-beta
AppPublisher=JRYCodes
DefaultDirName={localappdata}\Programs\Back Row
DefaultGroupName=Back Row
UninstallDisplayIcon={app}\Back-Row.exe
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=Back-Row-v0.1.0-beta-Windows-x64-Setup
Compression=zip

[Files]
Source: "{#StageDir}\Back-Row\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#StageDir}\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#StageDir}\GETTING_STARTED.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\bicycle-racks.pdf"; DestDir: "{app}"; Flags: ignoreversion

Source: "pin-to-taskbar.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Back Row"; Filename: "{app}\Back-Row.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\Back-Row.exe"; WorkingDir: "{app}"; Description: "Launch Back Row"; Flags: postinstall nowait skipifsilent runasoriginaluser
Filename: "{app}\pin-to-taskbar.txt"; Description: "Show how to pin Back Row to the taskbar"; Flags: postinstall shellexec nowait skipifsilent unchecked runasoriginaluser
