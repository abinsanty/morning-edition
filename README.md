# Morning Edition

Containerized daily newspaper generator. It researches current information through the OpenAI Responses API, creates a two-page PDF, and can submit the PDF to a printer using IPP.

## Quick start (Docker Desktop, Linux containers)

1. Copy `.env.example` to `.env` and set `OPENAI_API_KEY` and `OPENAI_MODEL`.
2. Run `docker compose up --build -d`.
3. Open `http://localhost:8000/health` to check the service.
4. Trigger a manual run with `Invoke-RestMethod -Method Post http://localhost:8000/run` in PowerShell. The API is bound to localhost only.
5. Find generated files under `MorningEdition/data/`.

The scheduler is set to 6:00 a.m. in `America/New_York`. `PRINT_ENABLED` defaults to `false`; set it to `true` only after the CUPS queue and printer connection are verified. The app submits PDFs to the private Compose CUPS service, which converts them for the printer. WSD discovery URLs are not valid printer URIs.

## Configuration

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | API credential, supplied through `.env` (never commit it) |
| `OPENAI_MODEL` | Model identifier enabled for the Responses API web search tool |
| `TIMEZONE` | Scheduler and edition timezone; defaults to `America/New_York` |
| `SCHEDULE_HOUR` / `SCHEDULE_MINUTE` | Local run time; defaults to 6:00 a.m. |
| `PRINTER_IPP_URI` | Confirmed physical printer IPP URI used by CUPS, e.g. `ipp://192.168.1.189/ipp/print` |
| `PRINT_ENABLED` | Must be `true` to submit the PDF; defaults to `false` |
| `DATA_DIR` | Persistent output and run history directory; defaults to `/data` |

## Portainer deployment

The Portainer stack pulls `abinsanty/morning-edition:latest` and `abinsanty/morning-edition-cups:latest` from Docker Hub. Both images are published for `linux/amd64` and `linux/arm64`. On the Ubuntu host, `uname -m` reports `x86_64`, which corresponds to Docker's `linux/amd64` platform.

For the build history, architecture troubleshooting, repeatable multi-platform build commands, and Buildx cleanup instructions, see [Multi-platform Docker image builds](docs/multi-platform-builds.md).

### Ports and healthchecks

The app listens on port `8000` inside its container. In `compose.portainer.yaml`, `127.0.0.1:8001:8000` maps host port `8001` to that container port; host port `8000` was already in use by Portainer. The `127.0.0.1` binding means the app is reachable from the Ubuntu host itself, for example over SSH, but is not directly exposed to other machines on the LAN.

Docker Compose port mappings use `HOST_PORT:CONTAINER_PORT`. The app and CUPS each have a healthcheck: the app check calls `/health` and verifies the scheduler is running, while the CUPS check verifies that its scheduler is responding. A healthy CUPS container alone does not confirm the app is healthy.

### Configuration and printing

For a Portainer stack deployed in the web editor, enter `OPENAI_API_KEY` and the physical printer's IPP address as stack environment variables. A `.env` file on the Mac is not automatically available to that stack. Keep the API key out of Compose files, documentation, and shared logs.

IPP is the network protocol used to submit print jobs. CUPS is the print server/spooler in the `cups` container. The physical printer URI is passed to CUPS as `PRINTER_DEVICE_URI`; CUPS exposes a queue named `MorningEdition` on the private Compose network. The app submits jobs to `ipp://cups:631/printers/MorningEdition`. The physical printer URI and this internal queue URI serve different purposes.

`PRINT_ENABLED=true` makes a new app run submit its generated PDF to the queue. With printing disabled, the app still generates and saves the PDF, which can be submitted separately. A successful test run generated a report, and a print test through the `MorningEdition` queue completed successfully.

### Persistent data permissions

The app runs as the non-root user `appuser` with UID/GID `10001`. Portainer bind-mounts a host directory at `/data` in the app container. On this host, the mounted directory needed to be owned by that UID/GID so the app could create dated report folders and update run history:

```sh
sudo chown -R 10001:10001 /data/compose/12/data
```

The host path is specific to this Portainer stack; verify the bind-mount source before applying the command on another host or stack. `sudo` was required for Docker CLI commands on the Ubuntu host because the SSH account did not have permission to access the Docker API socket.

## Notes

- The computer, Docker host, network, and printer must be available at scheduled time.
- CUPS is available only on the private Compose network; it is not published to the laptop's network. Its driverless queue is named `MorningEdition`.
- The app sends PDF jobs to `ipp://cups:631/printers/MorningEdition`; CUPS converts them to a format supported by the physical printer.
- App print jobs explicitly request two-sided, long-edge printing.
- A run is recorded as failed if it cannot create and verify exactly two US Letter pages. Printing is skipped in that case.
- `POST /run` starts a manual run in the background and returns immediately.
- This starter project does not yet add authentication to the local control endpoints. Keep port 8000 bound to localhost as configured.
