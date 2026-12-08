#!/usr/bin/env bash
# Start the demonstration on Linux. An optional first argument is a role, for example: loan-officer
# The port is open to this computer only, because the product has no password.

image="${LOS_DEMO_IMAGE:-ghcr.io/dullroar/reg-driven-los-poc:latest}"
role="$(printf '%s' "${1:-}" | tr '_' '-' | tr -cd 'a-z-')"
page="http://localhost:8000/start"
if [ -n "$role" ]; then
    page="$page/$role"
fi

healthy() {
    if command -v curl >/dev/null 2>&1; then
        curl -fsS --max-time 2 -o /dev/null http://localhost:8000/healthz 2>/dev/null
    elif command -v wget >/dev/null 2>&1; then
        wget -q -T 2 -t 1 -O /dev/null http://localhost:8000/healthz
    else
        docker exec los-demo python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)" >/dev/null 2>&1
    fi
}

if ! docker info >/dev/null 2>&1; then
    echo "Docker does not run on this computer. Start Docker Desktop, then try again."
    exit 1
fi

if docker container inspect los-demo >/dev/null 2>&1; then
    echo "Starting the demonstration that is on this computer."
    docker start los-demo >/dev/null || exit 1
else
    # An image that you name with LOS_DEMO_IMAGE and that is on this computer is used as it is.
    if [ -z "${LOS_DEMO_IMAGE:-}" ] || ! docker image inspect "$image" >/dev/null 2>&1; then
        echo "Getting the demonstration. The first time can take some minutes."
        if ! docker pull "$image" && ! docker image inspect "$image" >/dev/null 2>&1; then
            echo "The demonstration did not download. Check the network connection, then try again."
            exit 1
        fi
    fi
    docker run -d --name los-demo -p 127.0.0.1:8000:8000 -v los-demo-data:/data "$image" >/dev/null || {
        echo "The demonstration did not start. Another program can be using port 8000."
        exit 1
    }
fi

printf 'Waiting for the demonstration (120 seconds at most) '
deadline=$((SECONDS + 120))
until healthy; do
    if [ "$SECONDS" -ge "$deadline" ]; then
        echo
        echo "The demonstration did not answer. To see the reason, run: docker logs los-demo"
        exit 1
    fi
    printf '.'
    sleep 2
done
echo " ready."

echo "Opening $page"
xdg-open "$page" >/dev/null 2>&1 || echo "Open this address in your browser: $page"
echo "To stop the demonstration, run stop-los-demo.sh. Your work stays on this computer."
