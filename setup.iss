[Setup]
AppName=Descuentos Fibonacci
AppVersion=1.0
AppPublisher=Descuentos Fibonacci
DefaultDirName={userappdata}\DescuentosFibonacci
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=installer
OutputBaseFilename=DescuentosFibonacci_Setup
Compression=lzma
SolidCompression=yes
UninstallDisplayIcon={app}\DescuentosFibonacci.exe
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: checkedonce

[Files]
Source: "dist\DescuentosFibonacci.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "discount_calculator.py"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userdesktop}\Descuentos Fibonacci"; Filename: "{app}\DescuentosFibonacci.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\DescuentosFibonacci.exe"; Description: "Abrir Descuentos Fibonacci"; Flags: nowait postinstall skipifsilent