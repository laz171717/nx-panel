@echo off
chcp 65001 >nul
title Contraseña del Radar NEXUS
echo.
echo  CONTRASEÑA DEL RADAR NEXUS (para esta computadora)
echo  Escríbela y pulsa Enter. No se ve mientras escribes: es normal.
echo.
python "%~dp0radar.py" clave
echo.
pause
