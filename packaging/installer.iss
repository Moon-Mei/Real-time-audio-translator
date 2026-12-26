; Run through build.ps1. Installs for the current user only, so no admin rights are needed.
[Setup]
AppId={{6D0B6C1E-0C55-4B0E-9C39-3B5B8E2F7A41}
AppName=Real-time Audio Translator
AppVersion=1.0.0
AppPublisher=moon
DefaultDirName={autopf}\Real-time Audio Translator
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\RealTimeAudioTranslator.exe
OutputDir=..\dist
OutputBaseFilename=RealTimeAudioTranslator-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\RealTimeAudioTranslator\*"; DestDir: "{app}"; Flags: recursesubdirs

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[Icons]
Name: "{autoprograms}\Real-time Audio Translator"; Filename: "{app}\RealTimeAudioTranslator.exe"
Name: "{autodesktop}\Real-time Audio Translator"; Filename: "{app}\RealTimeAudioTranslator.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\RealTimeAudioTranslator.exe"; Description: "Start Real-time Audio Translator"; Flags: postinstall nowait skipifsilent

[Code]
procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usPostUninstall) and DirExists(ExpandConstant('{localappdata}\RealTimeAudioTranslator')) then
    if SuppressibleMsgBox('Also delete the downloaded speech model (3.1 GB) and your settings?',
        mbConfirmation, MB_YESNO, IDNO) = IDYES then
      DelTree(ExpandConstant('{localappdata}\RealTimeAudioTranslator'), True, True, True);
end;
