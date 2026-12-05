#!/bin/sh
set -eu

cups_server=127.0.0.1:631
export CUPS_SERVER=$cups_server
mkdir -p /run/cups
cupsd -f &
cups_pid=$!

until lpstat -h "$cups_server" -r >/dev/null 2>&1; do
    if ! kill -0 "$cups_pid" 2>/dev/null; then
        wait "$cups_pid"
        exit 1
    fi
    sleep 1
done

if [ -n "${PRINTER_DEVICE_URI:-}" ]; then
    attempt=0
    until lpadmin -h "$cups_server" -p MorningEdition -E -v "$PRINTER_DEVICE_URI" -m everywhere; do
        attempt=$((attempt + 1))
        if [ "$attempt" -ge 10 ]; then
            exit 1
        fi
        sleep 1
    done
    cupsaccept -h "$cups_server" MorningEdition
    cupsenable -h "$cups_server" MorningEdition
else
    printf '%s\n' 'PRINTER_DEVICE_URI is empty; CUPS is running without a printer queue.'
fi

wait "$cups_pid"