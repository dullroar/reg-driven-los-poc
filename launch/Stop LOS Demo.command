#!/bin/bash
# Stop the demonstration on macOS. The work stays in the volume `los-demo-data`.

# A double click does not always give the path to the Docker command.
PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin"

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
