# Morning Edition

Containerized daily newspaper generator. It researches current information through the OpenAI Responses API, creates a two-page PDF, and can submit the PDF to a printer using IPP.

## Quick start (Docker Desktop, Linux containers)

1. Copy `.env.example` to `.env` and set `OPENAI_API_KEY` and `OPENAI_MODEL`.
2. Run `docker compose up --build -d`.
3. Open `http://localhost:8000/health` to check the service.
4. Trigger a manual run with `Invoke-RestMethod -Method Post http://localhost:8000/run` in PowerShell. The API is bound to localhost only.
5. Find generated files under `MorningEdition/data/`.

The scheduler is set to 6:00 a.m. in `America/New_York`. `PRINT_ENABLED` defaults to `false`; set it to `true` only after `PRINTER_IPP_URI` is configured and the printer connection is verified. Printing uses IPP Print-Job directly; WSD discovery URLs are not valid print URIs.

## Configuration

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | API credential, supplied through `.env` (never commit it) |
| `OPENAI_MODEL` | Model identifier enabled for the Responses API web search tool |
| `TIMEZONE` | Scheduler and edition timezone; defaults to `America/New_York` |
| `SCHEDULE_HOUR` / `SCHEDULE_MINUTE` | Local run time; defaults to 6:00 a.m. |
| `PRINTER_IPP_URI` | Confirmed printer IPP URI, e.g. `ipp://192.168.1.189/<queue-path>` |
| `PRINT_ENABLED` | Must be `true` to submit the PDF; defaults to `false` |
| `DATA_DIR` | Persistent output and run history directory; defaults to `/data` |

## Notes

- The computer, Docker host, network, and printer must be available at scheduled time.
- A run is recorded as failed if it cannot create and verify exactly two US Letter pages. Printing is skipped in that case.
- `POST /run` starts a manual run in the background and returns immediately.
- This starter project does not yet add authentication to the local control endpoints. Keep port 8000 bound to localhost as configured.
