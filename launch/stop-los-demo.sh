#!/usr/bin/env bash
# Stop the demonstration on Linux. The work stays in the volume `los-demo-data`.

if ! docker info >/dev/null 2>&1; then
    echo "Docker does not run on this computer. Start Docker Desktop, then try again."
    exit 1
fi

if ! docker container inspect los-demo >/dev/null 2>&1; then
    echo "There is no demonstration to stop."
    exit 0
fi

docker stop los-demo >/dev/null || exit 1
echo "The demonstration is stopped. Your work stays on this computer."
