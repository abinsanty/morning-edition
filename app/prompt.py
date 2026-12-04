REPORT_PROMPT = r"""
Create today's edition of The Morning Edition. The report date and current time zone are supplied in the user message. Research current information during this run; never treat model memory as current reporting.

Return one JSON object with this shape:
{
  "weather": [{"location":"Raleigh, NC", "high":"", "low":"", "conditions":"", "precipitation":"", "wind":"", "sunrise":"", "sunset":"", "hourly":"", "recommendation":"", "sources":[{"label":"","url":""}]}, ...],
  "news": [{"section":"National/International/Triangle/Business/Technology", "headline":"", "summary":"", "date":"", "source":"", "url":"", "kind":"confirmed fact or analysis"}],
  "markets": {"retrieved_at":"", "market_status":"", "live_values":[{"index":"","value":"","change":"","as_of":""}], "latest_close":[{"index":"","value":"","change_percent":"","date":"","source":"","url":""}], "notable_moves":"", "economic_developments":"", "sources":[{"label":"","url":""}]},
  "this_week": [{"date":"","time_and_zone":"","event":"","source":"","url":""}],
  "calendar_note":"",
  "sports": {"nba_games":[{"matchup":"","score":"","takeaway":"","recap_url":""}], "nc_state":"", "other_major":"", "note":"", "sources":[{"label":"","url":""}]},
  "learning": {"topic":"","text":""},
  "suggestion": "",
  "journal_prompt": ""
}

Editorial requirements:
- Weather for Raleigh and Cary, North Carolina: high/low, day's conditions, precipitation chance, wind, sunrise/sunset, meaningful hourly changes, and concise clothing/outdoor advice. Mark unavailable fields unavailable.
- Balanced, significant national/international, Raleigh/Triangle, business/economic, and technology items (AI, software engineering, cloud/DevOps, cybersecurity, major technology-company announcements). Prefer primary sources. Include publication/event dates, source link, concise summary. Separate confirmed fact from analysis. Avoid repeating stories without a meaningful update.
- Markets: S&P 500, Nasdaq Composite, Dow Jones Industrial Average. Clearly separate verified live/intraday values with retrieval time and market status from latest completed-session closes, dates, and percentage changes. Never call a prior close live. If live data is unavailable or market closed, say so and provide latest verified close. Cite sources.
- This Monday-Sunday week: important events, economic releases, sports fixtures, and deadlines, with verified date and time zone. Include personal calendar only if an authorized readable calendar connection is actually available; otherwise say unavailable.
- Sports: previous night's NBA games in Eastern Time with matchups, final scores, short takeaways, and official NBA recap/highlight link when available; then NC State football and men's basketball. Only major other sports. Verify links and state when no games/highlights were available. Never invent scores, stats, or URLs.
- Add one short educational item, rotating across technology, science, history, economics, and other topics, and one concise actionable practical suggestion. Add one journal prompt.
- Keep the whole edition concise enough for a readable two-page newspaper. Include sources as direct URLs and make unavailable data explicit. Do not fabricate facts or links.
""".strip()
