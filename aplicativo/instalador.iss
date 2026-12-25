; Instalador do Vulto for Editors. Os dados da pessoa ficam em .vulto-editors, na pasta de usuário, e nunca entram nem saem por aqui.
[Setup]
AppId={{B1C7A7F2-5E0D-4C55-8F0B-93D1A4E6C210}
AppName=Vulto for Editors
AppVersion=1.4.1
VersionInfoVersion=1.4.1.0
DefaultDirName={localappdata}\Programs\Vulto for Editors
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
WizardStyle=modern dark
SetupIconFile=editors.ico
UninstallDisplayIcon={app}\Vulto for Editors.exe
UninstallDisplayName=Vulto for Editors
OutputDir=pronto
OutputBaseFilename=Instalar Vulto for Editors
Compression=lzma2
SolidCompression=yes
CloseApplications=no

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[InstallDelete]
Type: filesandordirs; Name: "{app}\programa"

[Files]
Source: "montado\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{userdesktop}\Vulto for Editors"; Filename: "{app}\Vulto for Editors.exe"
Name: "{userprograms}\Vulto for Editors"; Filename: "{app}\Vulto for Editors.exe"

[Registry]
; nome e ícone dos avisos do Windows
Root: HKCU; Subkey: "Software\Classes\AppUserModelId\Vulto.Editors"; ValueType: string; ValueName: "DisplayName"; ValueData: "Vulto for Editors"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\AppUserModelId\Vulto.Editors"; ValueType: string; ValueName: "IconUri"; ValueData: "{app}\editors.png"
; "abrir junto com o Windows" é ligado pela pessoa, dentro do app; aqui só some ao desinstalar
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "Vulto for Editors"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\Vulto for Editors.exe"; Description: "Abrir agora"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\Vulto for Editors.exe"; Parameters: "--sair"; RunOnceId: "sair"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\programa"

[Messages]
pt.ConfirmUninstall=Remover o %1 deste computador?%n%nSeus clientes, vídeos e leads continuam guardados na pasta .vulto-editors.

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  C: Integer;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\Vulto for Editors.exe')) then
    if (not Exec(ExpandConstant('{app}\Vulto for Editors.exe'), '--sair', '', SW_HIDE, ewWaitUntilTerminated, C)) or (C <> 0) then
      Result := 'Não consegui fechar o Vulto for Editors que está aberto. Feche pelo ícone perto do relógio, em Sair, e tente de novo.';
end;
