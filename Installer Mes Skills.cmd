@echo off
rem Double-clic : installe ou met a jour Mes Skills (fenetre Windows, raccourcis Bureau et menu Demarrer).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer.ps1"
if errorlevel 1 pause
