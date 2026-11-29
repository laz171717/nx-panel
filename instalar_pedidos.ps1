# Instala el buzón de pedidos del Radar NEXUS en ESTA computadora (una sola vez).
#   powershell -ExecutionPolicy Bypass -File instalar_pedidos.ps1 -Equipo HP      (o -Equipo ASUS)
# Crea la tarea programada «Radar NEXUS pedidos»: al iniciar sesión arranca escondido escuchar_pedidos.py.
# Quitar: Unregister-ScheduledTask -TaskName "Radar NEXUS pedidos" -Confirm:$false
param([Parameter(Mandatory = $true)][ValidateSet("HP", "ASUS")][string]$Equipo)
$aqui = $PSScriptRoot
$local = Join-Path $aqui "local"
New-Item -ItemType Directory -Force $local | Out-Null
$cfg = Join-Path $local "equipo.json"
if (-not (Test-Path $cfg)) { "{`"equipo`": `"$Equipo`"}" | Set-Content $cfg -Encoding UTF8 }
if (-not (Test-Path (Join-Path $local "clave.txt"))) { Write-Host "Falta la contraseña: primero ejecuta  python radar.py clave" -ForegroundColor Red; exit 1 }
$py = (Get-Command python -ErrorAction Stop).Source
$pyw = Join-Path (Split-Path $py) "pythonw.exe"
if (-not (Test-Path $pyw)) { $pyw = $py }
$accion = New-ScheduledTaskAction -Execute $pyw -Argument "`"$aqui\escuchar_pedidos.py`"" -WorkingDirectory $aqui
$disparo = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$ajustes = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "Radar NEXUS pedidos" -Action $accion -Trigger $disparo -Settings $ajustes -Description "Recoge los pedidos del Radar NEXUS para esta computadora ($Equipo)" -Force | Out-Null
Start-ScheduledTask -TaskName "Radar NEXUS pedidos"
Write-Host "Listo: esta computadora es $Equipo y ya escucha los pedidos del radar." -ForegroundColor Green
