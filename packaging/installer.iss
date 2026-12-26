; Chạy qua build.ps1. Cài cho riêng người dùng hiện tại nên không cần quyền quản trị.
[Setup]
AppId={{6D0B6C1E-0C55-4B0E-9C39-3B5B8E2F7A41}
AppName=JP Live Subtitles
AppVersion=1.0.0
AppPublisher=JP Live Subtitles contributors
DefaultDirName={autopf}\JP Live Subtitles
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\JPLiveSubtitles.exe
OutputDir=..\dist
OutputBaseFilename=JPLiveSubtitles-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\JPLiveSubtitles\*"; DestDir: "{app}"; Flags: recursesubdirs

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[Icons]
Name: "{autoprograms}\JP Live Subtitles"; Filename: "{app}\JPLiveSubtitles.exe"
Name: "{autodesktop}\JP Live Subtitles"; Filename: "{app}\JPLiveSubtitles.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\JPLiveSubtitles.exe"; Description: "Start JP Live Subtitles"; Flags: postinstall nowait skipifsilent

[Code]
procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usPostUninstall) and DirExists(ExpandConstant('{localappdata}\JPLiveSubtitles')) then
    if SuppressibleMsgBox('Also delete the downloaded speech model (3.1 GB) and your settings?',
        mbConfirmation, MB_YESNO, IDNO) = IDYES then
      DelTree(ExpandConstant('{localappdata}\JPLiveSubtitles'), True, True, True);
end;
