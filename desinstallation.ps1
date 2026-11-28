# Désinstalle « Mes Skills » : enlève l'appli et ses raccourcis. Tes skills (~\.claude\skills) et ta corbeille ne sont PAS touchés.
$cible = Join-Path $env:LOCALAPPDATA "Programs\MesSkills"
$p = (Get-NetTCPConnection -LocalPort 47800 -State Listen -ErrorAction SilentlyContinue).OwningProcess
if ($p) { Stop-Process -Id $p -Force; Start-Sleep -Seconds 1 }
$menu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
foreach ($lnk in (Join-Path $menu "Mes Skills.lnk"), (Join-Path $menu "Désinstaller Mes Skills.lnk"), (Join-Path ([Environment]::GetFolderPath("Desktop")) "Mes Skills.lnk")) {
  if (Test-Path $lnk) { Remove-Item $lnk -Force }
}
if (Test-Path $cible) { Remove-Item $cible -Recurse -Force }
Write-Host "Mes Skills est désinstallé. Tes skills sont toujours là." -ForegroundColor Green
Start-Sleep -Seconds 3
