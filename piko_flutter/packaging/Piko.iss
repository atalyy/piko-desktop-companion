#ifndef PikoVersion
  #error PikoVersion must be supplied by build.ps1
#endif

[Setup]
AppId={{0A5683DE-8DE0-4079-826B-869319AE82BD}
AppName=Piko (Flutter)
AppVersion={#PikoVersion}
AppPublisher=Piko — Desktop Companion
AppPublisherURL=https://atalyy.github.io/piko-download/
AppUpdatesURL=https://github.com/atalyy/piko-download/releases/latest
VersionInfoOriginalFileName=Piko-Setup.exe
DefaultDirName={localappdata}\Programs\Piko Flutter
DefaultGroupName=Piko (Flutter)
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Piko.exe
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
WizardStyle=modern
SetupIconFile=..\..\assets\piko.ico
OutputDir=..\dist
OutputBaseFilename=Piko-Setup
Compression=lzma2
SolidCompression=yes
RestartApplications=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\build\package\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Piko (Flutter)"; Filename: "{app}\Piko.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Piko (Flutter)"; Filename: "{app}\Piko.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Piko.exe"; Description: "{cm:LaunchProgram,Piko}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Command: String;
  RunKey: String;
  StartupName: String;
begin
  RunKey := 'Software\Microsoft\Windows\CurrentVersion\Run';
  StartupName := 'Piko Flutter Desktop Companion';
  if (CurUninstallStep = usPostUninstall) and
     RegQueryStringValue(HKCU, RunKey, StartupName, Command) and
     (CompareText(RemoveQuotes(Command), ExpandConstant('{app}\Piko.exe')) = 0) then
    RegDeleteValue(HKCU, RunKey, StartupName);
end;
