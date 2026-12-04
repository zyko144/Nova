$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
dotnet publish MediaHost/NovaMediaHost.csproj -c Release -r win-x64 --self-contained true -o MediaHost/bin-runtime
if ($LASTEXITCODE -ne 0) { throw 'Compilation du moteur vidéo échouée' }
Copy-Item neocine-trailer.js MediaHost/bin-runtime/neocine-trailer.js -Force
Copy-Item autofill.js MediaHost/bin-runtime/autofill.js -Force
Copy-Item protection.js MediaHost/bin-runtime/protection.js -Force
python render_menu_icons.py
if ($LASTEXITCODE -ne 0) { throw 'Rendu des icônes de menu échoué' }
New-Item -ItemType Directory -Force MediaHost/bin-runtime/MenuIcons | Out-Null
Copy-Item build/menu-icons/* -Destination MediaHost/bin-runtime/MenuIcons -Recurse -Force
New-Item -ItemType Directory -Force MediaHost/bin-runtime/Extensions | Out-Null
Copy-Item blocker/ubol -Destination MediaHost/bin-runtime/Extensions/ -Recurse -Force
python version_resource.py
python -m PyInstaller --version-file build/Nova-version.txt --clean --noconfirm --windowed --icon nova.ico --add-data "assets;assets" --add-data "update-install.ps1;." --add-data "autofill.js;." --add-data "protection.js;." --add-data "yoru_media.js;." --add-data "yoru_platforms.json;." --add-data "private-cleanup.ps1;." --add-data "integrate-windows.ps1;." --name Nova main.py
if ($LASTEXITCODE -ne 0) { throw 'Compilation échouée' }
# Qt 6.12 utilise les fonctions ICU du système Windows. Une autre icuuc.dll
# collectée par PyInstaller peut masquer celle du système et bloquer QtCore.
$icuFile = Join-Path $PSScriptRoot 'dist/Nova/_internal/icuuc.dll'
if (Test-Path -LiteralPath $icuFile) {
    Move-Item -LiteralPath $icuFile -Destination (Join-Path $PSScriptRoot 'build/icuuc-excluded.dll') -Force
}
New-Item -ItemType Directory -Force dist/Nova/MediaHost | Out-Null
Copy-Item MediaHost/bin-runtime/* -Destination dist/Nova/MediaHost -Recurse -Force
Copy-Item Configurer-Google-Nova.ps1,Configurer-Google.cmd dist/Nova/ -Force
Write-Output 'Prêt : dist/Nova/Nova.exe'
