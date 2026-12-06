; Installer für den Filament-Manager (wird von GitHub Actions mit Inno Setup gebaut)
; Installiert ohne Admin-Rechte nach %LOCALAPPDATA%\Programs\Filament-Manager,
; legt Startmenü- und (auf Wunsch) Desktop-Verknüpfung an und erscheint unter „Apps“ zum Deinstallieren.
; Deine Daten liegen getrennt davon in Dokumente\Filament-Manager und bleiben beim Deinstallieren erhalten.

#ifndef MyAppVersion
  #define MyAppVersion "0.0"
#endif

[Setup]
AppId={{6E2A7F31-4C0B-4D7E-9B52-D3C8A1F0E415}
AppName=Filament-Manager
AppVersion={#MyAppVersion}
AppVerName=Filament-Manager {#MyAppVersion}
AppPublisher=druck.ente
AppPublisherURL=https://github.com/3dbananen24-max/filament-manager
DefaultDirName={localappdata}\Programs\Filament-Manager
DefaultGroupName=Filament-Manager
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Filament-Manager-Setup
SetupIconFile=filament.ico
UninstallDisplayIcon={app}\Filament-Manager.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Verknüpfung auf dem Desktop anlegen"; GroupDescription: "Zusätzlich:"

[Files]
Source: "dist\Filament-Manager.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "filament.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Filament-Manager"; Filename: "{app}\Filament-Manager.exe"
Name: "{group}\Filament-Manager deinstallieren"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Filament-Manager"; Filename: "{app}\Filament-Manager.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Filament-Manager.exe"; Description: "Filament-Manager jetzt starten"; Flags: nowait postinstall skipifsilent
