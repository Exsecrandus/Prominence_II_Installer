[Setup]
AppId={{8B6E4F2A-7C91-4A1D-9E5B-2F3C8D1A6E40}
AppName=Prominence II: Hasturian Era (RU) Installer
AppVersion=1.0.0
AppPublisher=Prominence II RU
AppPublisherURL=https://github.com/Exsecrandus/Prominence_II_Installer
AppSupportURL=https://github.com/Exsecrandus/Prominence_II_Installer/issues
DefaultDirName={localappdata}\Programs\Prominence II RU Installer
DefaultGroupName=Prominence II RU Installer
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Prominence_II_RU_Installer_Setup
SetupIconFile=bin\prominence_icon.ico
UninstallDisplayIcon={app}\Prominence_II_RU_Installer.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
VersionInfoVersion=1.0.0.0
VersionInfoCompany=Prominence II RU
VersionInfoDescription=Prominence II: Hasturian Era (RU) Installer Setup
VersionInfoProductName=Prominence II: Hasturian Era (RU) Installer
VersionInfoProductVersion=1.0.0.0

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "dist\main.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Prominence II RU Installer"; Filename: "{app}\Prominence_II_RU_Installer.exe"

[Run]
Filename: "{app}\Prominence_II_RU_Installer.exe"; Description: "Запустить Prominence II RU Installer"; Flags: nowait postinstall skipifsilent
