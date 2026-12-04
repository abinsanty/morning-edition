# Morning Edition Container App Plan

## Goal

Recreate the Morning Edition scheduled task as a containerized app that produces a personalized, two-page newspaper and prints it every morning at **6:00 a.m. America/New_York**.

## Daily workflow

1. **Research and write:** Use the OpenAI Responses API with web search for current information. Preserve source names, URLs, dates, and retrieval times. Cover Raleigh and Cary weather; national, international, Triangle, business, and technology news; markets; the current Monday–Sunday week's events; previous night's NBA results and NC State coverage; a rotating learning item, practical suggestion, and journal prompt. Label unavailable information and never guess.
2. **Create the PDF:** Generate `Morning_Edition_YYYY-MM-DD.pdf` for the current America/New_York date. Use black and white, US Letter portrait, exactly two pages, readable type at least 10 pt, source links, and ruled journal space. Trim lower-priority content rather than shrinking text if the report is too long.
3. **Print:** Verify the PDF's page count and page size, then submit it to the network printer. Record research, PDF, and print status for each run.

## Hosting

- Develop with Docker Desktop's Linux container mode while the Linux VM is installing.
- Use the same Dockerfile and Compose setup in the Linux VM under VirtualBox when ready.
- Persist PDFs and run history in a mounted folder. Keep the API key in an environment secret, not in source control.
- Configure the scheduler with the IANA timezone `America/New_York` so 6:00 a.m. follows daylight saving changes.
- For unattended runs, the computer, Docker host, network, and printer must be available at 6:00 a.m. The VM can be configured to start with Windows after setup.

## Printer

The printer is a Canon LBP121/122 at `192.168.1.189`. The supplied `http://192.168.1.189:80/wsd/mex` is a WSD discovery endpoint, not a print queue URI. Canon lists IPP support for this printer family. During setup, confirm IPP is enabled, determine the exact queue URI, and test connectivity before enabling scheduled printing. A DHCP reservation can keep the printer address stable.

## First implementation milestones

1. Scaffold the container, configuration, health/status endpoint, scheduler, report generation, and PDF output.
2. Exercise research and PDF creation in Docker Desktop.
3. Configure and verify printer submission over IPP without sending unintended print jobs.
4. Move the same Compose project to the Linux VM; configure startup and unattended scheduling.

## Original editorial and print requirements

- Current reporting; prefer primary sources where possible. Include publication/event dates and source links. Separate confirmed facts from analysis; avoid repeating stories without a meaningful update.
- Weather for Raleigh and Cary: highs/lows, conditions through the day, precipitation chance, wind, sunrise/sunset, meaningful hourly changes, and a concise clothing/outdoor recommendation. Label missing fields unavailable.
- Markets: S&P 500, Nasdaq Composite, Dow. Separate time-stamped live/intraday values and market status from the latest completed session's close, date, and percent change. Never label a prior close as live.
- This week: significant upcoming events, economic releases, sports fixtures, and deadlines with verified dates and time zones. Include personal calendar items only when an authorized readable connection exists; otherwise say they were unavailable.
- Sports: prior night's NBA games in Eastern Time, scores, takeaways, and verified official NBA recap/highlight links when available; then NC State football and men's basketball. State when there were no games or official highlights are unavailable.
- Rotate the short learning item and practical suggestion; add one journal prompt with generous ruled space.
- PDF: exactly two US Letter portrait pages, grayscale only, traditional newspaper style, 0.45-inch minimum margins, body type 10–11.5 pt, section headings 13–15 pt, title 22–28 pt, adequate line spacing, links, and useful labeled visuals where space allows. Verify page count, paper size, and minimum body type before delivery.
