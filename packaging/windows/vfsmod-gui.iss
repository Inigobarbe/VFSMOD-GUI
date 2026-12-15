; Instalador de Windows de VFSMOD GUI (Inno Setup 6).
; Lo llama packaging/build.py, que le pasa:
;   /DSourceDir=<carpeta generada por PyInstaller + archivos>  /DOutputDir=<salida>  /DMyAppVersion=<versión>
; Basado en C:\vfsmod_distributions\inno_setup_windows.iss, pero sin rutas fijas.

#define MyAppName "Vfsmod"
#ifndef MyAppVersion
  #define MyAppVersion "1.0"
#endif
#define MyAppPublisher "Iñigo Barberena"
#define MyAppURL "https://github.com/Inigobarbe/VFSMOD-GUI"
#define MyAppExeName "vfsmod-gui.exe"
#ifndef SourceDir
  #define SourceDir "..\..\build_ci\dist\vfsmod-gui"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\build_ci\out"
#endif

[Setup]
; Mismo AppId que el instalador antiguo, para que se actualice encima de las versiones ya instaladas
AppId={{3A2D238E-2117-47C5-9A5B-BAB5E373FF84}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName=C:\vfsmod-gui
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
UsePreviousAppDir=no
LicenseFile={#SourceDir}\license.txt
PrivilegesRequired=lowest
OutputDir={#OutputDir}
OutputBaseFilename=vfsmod_gui_setup
SetupIconFile={#SourceDir}\icon.ico
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Borra las librerías de la versión anterior (si no, quedan .pyd viejos, p. ej. psutil, que rompen el arranque).
; Solo _internal: inputs/, output/ y demás carpetas del usuario no se tocan.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
; build.py ya deja en SourceDir solo lo que hay que instalar
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
