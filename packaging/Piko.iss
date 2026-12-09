#ifndef PikoVersion
  #error PikoVersion must be supplied by build.ps1
#endif

#define PikoName "Piko"

[Setup]
AppId={{D6078B54-57A4-420F-BFB6-3EC73920B7A1}
AppName={#PikoName}
AppVersion={#PikoVersion}
VersionInfoVersion={#PikoVersion}
VersionInfoProductName=Piko — Desktop Companion
VersionInfoDescription=Piko — Desktop Companion Setup
VersionInfoOriginalFileName=Piko-Setup.exe
AppPublisher=Piko — Desktop Companion
AppPublisherURL=https://atalyy.github.io/piko-download/
AppUpdatesURL=https://github.com/atalyy/piko-download/releases/latest
DefaultDirName={localappdata}\Programs\Piko
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Piko.exe
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
WizardStyle=modern
SetupIconFile=..\assets\piko.ico
OutputDir=..\dist
OutputBaseFilename=Piko-Setup
Compression=lzma2
SolidCompression=yes
RestartApplications=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
turkish.KeepInstallDir=Güncelleme için mevcut kurulum konumunu kullanın. Kurulum konumu: %1
english.KeepInstallDir=Use the existing installation folder for the update. Installation folder: %1

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\build\frozen\Piko\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Piko"; Filename: "{app}\Piko.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Piko"; Filename: "{app}\Piko.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Piko.exe"; Description: "{cm:LaunchProgram,Piko}"; Flags: nowait postinstall skipifsilent

[Code]
const
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{D6078B54-57A4-420F-BFB6-3EC73920B7A1}_is1';
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';
  StartupName = 'Piko Desktop Companion';
  LegacyStartupName = 'Popo Desktop Companion';

var
  PreviousDirectory: String;
  LegacyExe: String;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if RegQueryStringValue(HKCU, UninstallKey, 'InstallLocation', PreviousDirectory) and
      (PreviousDirectory <> '') and DirExists(PreviousDirectory) then
  begin
    if CompareText(RemoveBackslashUnlessRoot(PreviousDirectory),
        RemoveBackslashUnlessRoot(ExpandConstant('{app}'))) <> 0 then
    begin
      Result := FmtMessage(CustomMessage('KeepInstallDir'), [PreviousDirectory]);
      Exit;
    end;
    if FileExists(ExpandConstant('{app}\Popo.exe')) then
      LegacyExe := ExpandConstant('{app}\Popo.exe');
  end;
end;

procedure RegisterExtraCloseApplicationsResources;
begin
  if LegacyExe <> '' then
    RegisterExtraCloseApplicationsResource(True, LegacyExe);
end;

function StartupTargets(const ValueName, Executable: String): Boolean;
var
  Command: String;
begin
  Result := RegQueryStringValue(HKCU, RunKey, ValueName, Command) and
    (CompareText(RemoveQuotes(Command), Executable) = 0);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and (LegacyExe <> '') then
  begin
    if StartupTargets(LegacyStartupName, LegacyExe) then
    begin
      if not RegValueExists(HKCU, RunKey, StartupName) and
          not RegWriteStringValue(HKCU, RunKey, StartupName,
            '"' + ExpandConstant('{app}\Piko.exe') + '"') then
      begin
        Log('Could not migrate the legacy startup entry.');
        Exit;
      end;
      RegDeleteValue(HKCU, RunKey, LegacyStartupName);
    end;
    if not DeleteFile(LegacyExe) then
      RestartReplace(LegacyExe, '');
    DeleteFile(ExpandConstant('{autoprograms}\Popo Desktop Companion.lnk'));
    DeleteFile(ExpandConstant('{autodesktop}\Popo.lnk'));
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and
      StartupTargets(StartupName, ExpandConstant('{app}\Piko.exe')) then
    RegDeleteValue(HKCU, RunKey, StartupName);
end;
