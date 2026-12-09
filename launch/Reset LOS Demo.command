#!/bin/bash
# Delete all demonstration work on macOS, then start again. An optional first argument is a role.

# A double click does not always give the path to the Docker command.
PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin"

if ! docker info >/dev/null 2>&1; then
    echo "Docker does not run on this computer. Start Docker Desktop, then try again."
    exit 1
fi

read -r -p "Delete all demonstration work and start again? (y/n) " answer
case "$answer" in
    y | Y) ;;
    *)
        echo "Nothing changed."
        exit 0
        ;;
esac

if docker container inspect los-demo >/dev/null 2>&1; then
    docker rm -f los-demo >/dev/null || exit 1
fi
if docker volume inspect los-demo-data >/dev/null 2>&1; then
    docker volume rm los-demo-data >/dev/null || exit 1
fi

exec bash "$(dirname "$0")/Start LOS Demo.command" "$@"
