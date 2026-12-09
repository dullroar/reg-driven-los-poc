@echo off
rem Stop the demonstration on Windows. The work stays in the volume `los-demo-data`.
setlocal

docker info >nul 2>&1
if errorlevel 1 (
    echo Docker does not run on this computer. Start Docker Desktop, then try again.
    pause
    exit /b 1
)

docker container inspect los-demo >nul 2>&1
if errorlevel 1 (
    echo There is no demonstration to stop.
    pause
    exit /b 0
)

docker stop los-demo >nul || (
    echo The demonstration did not stop. Try again.
    pause
    exit /b 1
)
echo The demonstration is stopped. Your work stays on this computer.
pause
