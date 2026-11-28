# Installe (ou met à jour) « Mes Skills » : l'appli qui montre tes skills Claude, dans sa propre fenêtre Windows.
# Double-clique sur « Installer Mes Skills.cmd ». Tes données (fiches.json, traductions.json) ne sont jamais écrasées.
$ErrorActionPreference = "Stop"
$ici = $PSScriptRoot
$cible = Join-Path $env:LOCALAPPDATA "Programs\MesSkills"
Write-Host "Installation de Mes Skills..." -ForegroundColor Cyan

# 1. Python : il fait tourner le petit serveur local (port 47800, accessible seulement depuis ce PC)
function Find-Python { foreach ($c in "py", "python") { if (Get-Command $c -ErrorAction SilentlyContinue) { return $c } } }
$py = Find-Python
if (-not $py) {
  Write-Host "Python n'est pas installé : je l'installe avec winget..." -ForegroundColor Yellow
  winget install -e --id Python.Python.3.13 --scope user --accept-package-agreements --accept-source-agreements
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
  $py = Find-Python
  if (-not $py) { throw "Python introuvable. Installe-le depuis https://www.python.org (coche « Add python.exe to PATH »), puis relance." }
}
$python = (& $py -c "import sys; print(sys.executable)").Trim()
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"

# 2. pywebview : la vraie fenêtre Windows (moteur WebView2, déjà présent dans Windows 10/11)
& $python -m pip install --user --quiet --disable-pip-version-check pywebview
if ($LASTEXITCODE) { Write-Host "pywebview n'a pas pu s'installer : l'appli s'ouvrira dans une fenêtre Edge à la place." -ForegroundColor Yellow }

# 3. Arrêter l'appli si elle tourne, pour charger la nouvelle version
$p = (Get-NetTCPConnection -LocalPort 47800 -State Listen -ErrorAction SilentlyContinue).OwningProcess
if ($p) { $p | Sort-Object -Unique | ForEach-Object { Stop-Process -Id $_ -Force }; Start-Sleep -Seconds 1 }

# 4. Copier les fichiers (rien à copier si on lance l'installeur depuis le dossier déjà installé)
if ([IO.Path]::GetFullPath($ici).TrimEnd('\') -ne [IO.Path]::GetFullPath($cible).TrimEnd('\')) {
  New-Item -ItemType Directory -Force $cible, (Join-Path $cible "img") | Out-Null
  foreach ($f in "index.html", "serveur.py", "icone.ico", "installer.ps1", "Installer Mes Skills.cmd", "desinstallation.ps1", "LISEZ-MOI-CLAUDE.md") {
    if (Test-Path (Join-Path $ici $f)) { Copy-Item (Join-Path $ici $f) $cible -Force }
  }
  Copy-Item (Join-Path $ici "img\*.png") (Join-Path $cible "img") -Force
  foreach ($f in "fiches.json", "traductions.json") {  # les notes de l'utilisateur : seulement si elles n'existent pas encore
    if (-not (Test-Path (Join-Path $cible $f)) -and (Test-Path (Join-Path $ici $f))) { Copy-Item (Join-Path $ici $f) $cible }
  }
}

# 5. Raccourcis : Bureau et menu Démarrer
$sh = New-Object -ComObject WScript.Shell
$menu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
foreach ($lnk in (Join-Path $menu "Mes Skills.lnk"), (Join-Path ([Environment]::GetFolderPath("Desktop")) "Mes Skills.lnk")) {
  $l = $sh.CreateShortcut($lnk); $l.TargetPath = $pythonw; $l.Arguments = "`"$cible\serveur.py`""
  $l.WorkingDirectory = $cible; $l.IconLocation = "$cible\icone.ico"; $l.Description = "Mes skills Claude"; $l.Save()
}
$l = $sh.CreateShortcut((Join-Path $menu "Désinstaller Mes Skills.lnk")); $l.TargetPath = "powershell.exe"
$l.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$cible\desinstallation.ps1`""; $l.IconLocation = "$cible\icone.ico"; $l.Save()

# 6. Lancer
Start-Process $pythonw "`"$cible\serveur.py`"" -WorkingDirectory $cible
Write-Host "C'est installé ! Mes Skills s'ouvre. Raccourcis : Bureau et menu Démarrer." -ForegroundColor Green
Start-Sleep -Seconds 3
