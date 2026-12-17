@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$d=[Environment]::GetFolderPath('Desktop');" ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'Oxyopes.lnk'));" ^
  "$s.TargetPath='%~dp0iniciar.bat';" ^
  "$s.WorkingDirectory='%~dp0';" ^
  "$s.IconLocation='%~dp0oxyopes.ico,0';" ^
  "$s.WindowStyle=7;" ^
  "$s.Description='Capturas de pagina completa';" ^
  "$s.Save()"
echo Acceso directo creado en el Escritorio.
ping -n 3 127.0.0.1 >nul
