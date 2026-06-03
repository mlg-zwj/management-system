@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$redisDir = Resolve-Path '%~dp0..\redis'; $connected = $false; try { $client = New-Object Net.Sockets.TcpClient; $task = $client.ConnectAsync('127.0.0.1', 6379); $connected = $task.Wait(1000) -and $client.Connected; $client.Close() } catch {}; if (-not $connected) { Start-Process -FilePath (Join-Path $redisDir 'redis-server.exe') -ArgumentList (Join-Path $redisDir 'redis.windows.conf') -WorkingDirectory $redisDir -WindowStyle Hidden; Start-Sleep -Seconds 2 }"
cd /d "%~dp0ruoyi-fastapi-backend"
py -3.11 app.py --env=dev
pause
