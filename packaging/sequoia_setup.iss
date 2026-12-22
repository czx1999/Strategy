; Inno Setup 安装脚本（Windows）
; 使用前先在 Windows 上运行 packaging\build_windows.bat 生成 dist\Sequoia-X\
; 然后用 Inno Setup 6 编译本文件，输出 dist\Sequoia-X_Setup_1.0.0.exe

#define MyAppName "Sequoia-X 选股"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Sequoia-X"
#define MyAppExeName "Sequoia-X.exe"

[Setup]
AppId={{8D6E6E0B-7C7B-4F49-9D6F-5C9A6E2F7A11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Sequoia-X
DefaultGroupName=Sequoia-X
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Sequoia-X_Setup_{#MyAppVersion}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ShowLanguageDialog=no
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务:"

[Files]
Source: "..\dist\Sequoia-X\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Sequoia-X 选股"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Sequoia-X 选股"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "立即启动 Sequoia-X 选股"; Flags: nowait postinstall skipifsilent
