Write-Host "--- INICIANDO LIMPIEZA ---" -ForegroundColor Cyan
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
Remove-Item -Force NexusBar_Installer_v1.exe -ErrorAction SilentlyContinue
Write-Host "Carpetas antiguas eliminadas." -ForegroundColor Green

Write-Host "`n--- COMPILANDO NEXUS BAR (Paso 1) ---" -ForegroundColor Cyan
pyinstaller -y NexusBar.spec

Write-Host "`n--- COMPILANDO KEYGEN (Paso 2) ---" -ForegroundColor Cyan
pyinstaller -y NexusBar_Keygen.spec

Write-Host "`n--- CREANDO INSTALADOR FINAL (Paso 3) ---" -ForegroundColor Cyan
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" setup.iss

Write-Host "`n--- PROCESO TERMINADO ---" -ForegroundColor Green
Write-Host "El instalador NexusBar_Installer_v1.exe ha sido generado." -ForegroundColor Yellow
