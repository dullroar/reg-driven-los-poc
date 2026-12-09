@echo off
rem Delete all demonstration work on Windows, then start again. An optional first argument is a role.
setlocal

docker info >nul 2>&1
if errorlevel 1 (
    echo Docker does not run on this computer. Start Docker Desktop, then try again.
    pause
    exit /b 1
)

set "ANSWER="
set /p "ANSWER=Delete all demonstration work and start again? (y/n) "
if /i not "%ANSWER%"=="y" (
    echo Nothing changed.
    pause
    exit /b 0
)

docker container inspect los-demo >nul 2>&1 && (
    docker rm -f los-demo >nul || (
        echo The demonstration was not removed. Try again.
        pause
        exit /b 1
    )
)
docker volume inspect los-demo-data >nul 2>&1 && (
    docker volume rm los-demo-data >nul || (
        echo The demonstration data was not removed. Try again.
        pause
        exit /b 1
    )
)

call "%~dp0Start LOS Demo.cmd" %1
