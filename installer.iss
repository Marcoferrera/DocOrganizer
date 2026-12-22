; Nome e versão usados no instalador e na lista de aplicativos do Windows.
#define AppName "Docorganizer"
#define AppVersion "3.0.2-rc.3"

; Instala por usuário, define a pasta de saída e mantém o identificador de atualização.
[Setup]
AppId={{B07CE6F3-73D6-4D7D-92B9-1FC5E5615C2A}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\DocOrganizer2
DefaultGroupName={#AppName}
OutputDir=dist\installer
OutputBaseFilename=Docorganizer-3.0.2-rc.3-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\DocOrganizer2.exe
WizardStyle=modern
LicenseFile=LICENSE
SetupIconFile=assets\docorganizer.ico

; Inclui a distribuição do PyInstaller e os avisos das licenças.
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Files]
Source: "dist\DocOrganizer2\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

; Cria atalhos de uso e um acesso ao desinstalador nativo na pasta instalada.
[Icons]
Name: "{app}\Desinstalar Docorganizer"; Filename: "{uninstallexe}"
Name: "{group}\Docorganizer"; Filename: "{app}\DocOrganizer2.exe"
Name: "{autodesktop}\Docorganizer"; Filename: "{app}\DocOrganizer2.exe"; Tasks: desktopicon

; O atalho da área de trabalho depende de escolha explícita.
[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"; Flags: unchecked

; Oferece abrir a interface ao final da instalação interativa.
[Run]
Filename: "{app}\DocOrganizer2.exe"; Description: "Abrir Docorganizer"; Flags: nowait postinstall skipifsilent
