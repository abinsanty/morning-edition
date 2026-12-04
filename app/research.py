import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from openai import OpenAI

from .prompt import REPORT_PROMPT


def create_report() -> tuple[dict, str]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")
    model = os.getenv("OPENAI_MODEL", "gpt-5-mini").strip()
    timezone = os.getenv("TIMEZONE", "America/New_York")
    now = datetime.now(ZoneInfo(timezone))
    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=model,
        tools=[{"type": "web_search"}],
        text={"format": {"type": "json_object"}},
        input=(
            f"Edition date: {now:%A, %B %-d, %Y}. Current local time: {now:%Y-%m-%d %H:%M %Z}. "
            "Return only the requested JSON object.\n\n" + REPORT_PROMPT
        ),
    )
    raw = response.output_text.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    try:
        report = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"The research response was not valid JSON: {exc}") from exc
    if not isinstance(report, dict):
        raise RuntimeError("The research response must be a JSON object")
    report["edition_date"] = now.strftime("%Y-%m-%d")
    report["edition_label"] = now.strftime("%A, %B %d, %Y")
    report["timezone"] = timezone
    return report, response.id
