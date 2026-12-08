@echo off
rem Start the demonstration on Windows. An optional first argument is a role, for example: loan-officer
rem The port is open to this computer only, because the product has no password.
rem This file has no label, so that it works with each form of line end.
setlocal

set "IMAGE=ghcr.io/dullroar/reg-driven-los-poc:latest"
if defined LOS_DEMO_IMAGE set "IMAGE=%LOS_DEMO_IMAGE%"
set "PAGE=http://localhost:8000/start"
set "ROLE=%~1"
if defined ROLE set "ROLE=%ROLE:_=-%"
if defined ROLE set "PAGE=http://localhost:8000/start/%ROLE%"

docker info >nul 2>&1
if errorlevel 1 (
    echo Docker does not run on this computer. Start Docker Desktop, then try again.
    pause
    exit /b 1
)

set "EXISTS="
docker container inspect los-demo >nul 2>&1
if not errorlevel 1 set "EXISTS=1"

rem An image that you name with LOS_DEMO_IMAGE and that is on this computer is used as it is.
set "LOCAL="
if defined LOS_DEMO_IMAGE docker image inspect "%IMAGE%" >nul 2>&1 && set "LOCAL=1"

if not defined EXISTS if not defined LOCAL (
    echo Getting the demonstration. The first time can take some minutes.
    docker pull "%IMAGE%" || docker image inspect "%IMAGE%" >nul 2>&1 || (
        echo The demonstration did not download. Check the network connection, then try again.
        pause
        exit /b 1
    )
)

if defined EXISTS (
    echo Starting the demonstration that is on this computer.
    docker start los-demo >nul || (
        echo The demonstration did not start. Another program can be using port 8000.
        pause
        exit /b 1
    )
) else (
    docker run -d --name los-demo -p 127.0.0.1:8000:8000 -v los-demo-data:/data "%IMAGE%" >nul || (
        echo The demonstration did not start. Another program can be using port 8000.
        pause
        exit /b 1
    )
)

rem 60 tries of 2 seconds or less each: 120 seconds at most.
<nul set /p "=Waiting for the demonstration (120 seconds at most) "
set "READY="
for /l %%i in (1,1,60) do if not defined READY (
    curl.exe -fsS --max-time 1 -o nul http://localhost:8000/healthz >nul 2>&1 && set "READY=1"
    <nul set /p "=."
    ping -n 2 127.0.0.1 >nul
)
echo.

if not defined READY (
    echo The demonstration did not answer. To see the reason, run: docker logs los-demo
    pause
    exit /b 1
)

echo Opening %PAGE%
start "" "%PAGE%"
echo If no page opens, open this address in your browser: %PAGE%
echo To stop the demonstration, open Stop LOS Demo. Your work stays on this computer.
pause
