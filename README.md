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

## Notes

- The computer, Docker host, network, and printer must be available at scheduled time.
- CUPS is available only on the private Compose network; it is not published to the laptop's network. Its driverless queue is named `MorningEdition`.
- The app sends PDF jobs to `ipp://cups:631/printers/MorningEdition`; CUPS converts them to a format supported by the physical printer.
- App print jobs explicitly request two-sided, long-edge printing.
- A run is recorded as failed if it cannot create and verify exactly two US Letter pages. Printing is skipped in that case.
- `POST /run` starts a manual run in the background and returns immediately.
- This starter project does not yet add authentication to the local control endpoints. Keep port 8000 bound to localhost as configured.
