[Setup]
AppId={{B119468B-DB81-4E95-8396-A6A1028CF6C1}
AppName=Dynaspede Condition Monitoring
AppVersion=1.0.0
AppPublisher=Dynaspede Integrated Systems Pvt. Ltd.
DefaultDirName={autopf}\Dynaspede\ConditionMonitoring
DefaultGroupName=Dynaspede
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\installer-output
OutputBaseFilename=ConditionMonitoring-Setup
SetupIconFile=..\cm-src\assets\dynaspede.ico
UninstallDisplayIcon={app}\ConditionMonitoring.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\cm-src\dist\ConditionMonitoring\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Condition Monitoring"; Filename: "{app}\ConditionMonitoring.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Condition Monitoring"; Filename: "{app}\ConditionMonitoring.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\ConditionMonitoring.exe"; Description: "Launch Condition Monitoring"; Flags: nowait postinstall skipifsilent
