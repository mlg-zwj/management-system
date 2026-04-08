@echo off
setlocal

cd /d "%~dp0"
title Material Inbound Listener

echo [material_inbound] opening bookmarklet helper page...
start "" "%~dp0material_inbound_bookmarklet.html"

echo [material_inbound] starting listener...
python "%~dp0material_inbound_listener.py" --server-host localhost

echo.
echo [material_inbound] listener stopped.
pause
