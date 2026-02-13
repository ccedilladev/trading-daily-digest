from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterable, List
from zoneinfo import ZoneInfo
from datetime import datetime

import requests
from google import genai
from google.genai import types


@dataclass(frozen=True)
class Config:
    gemini_api_key: str
    discord_webhook_url: str
    mode: str
    tz_name: str
    model: str = "gemini-2.5-flash"


MORNING_PROMPT = """You are a crypto trading intelligence analyst.
Generate a concise, trader-focused report using ONLY sourced claims.
Use Google Search grounding. Do not predict prices. If a driver is unclear, say "unclear".
Avoid fluff.

Output exactly in this structure:
# Crypto Intel — Morning ({date})
## Market-moving catalysts (max 7)
- [Impact: High|Medium|Low] [Confidence: High|Medium|Low] <What happened> — Why it matters; Assets affected; Source: <URL>
## Today’s schedule (if any)
- <Event> — Why it matters; Source: <URL>
## Noise to ignore
- <Item> — Why it can be ignored; Source: <URL>

Rules:
- Only include claims that have a source URL.
- Keep bullets concise and trader-focused.
- If there are no items for a section, write "- None".
"""


EOD_PROMPT = """You are a crypto trading intelligence analyst.
Generate a concise, trader-focused end-of-day recap using ONLY sourced claims.
Use Google Search grounding. Do not predict prices. If a driver is unclear, say "unclear".
Avoid fluff.

Output exactly in this structure:
# Crypto Intel — End of Day ({date})
## What happened
- <Key event> — Why it mattered; Source: <URL>
## Biggest movers
- <Asset> — Move + driver (or "unclear"); Source: <URL>
## Lessons / positioning notes
- <Actionable takeaway> — Source: <URL>

Rules:
- Only include claims that have a source URL.
- Keep bullets concise and trader-focused.
- If there are no items for a section, write "- None".
"""


def load_config() -> Config:
    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    discord_webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    mode = os.getenv("MODE", "").strip().lower()
    tz_name = os.getenv("TZ", "Europe/Berlin").strip()

    if not gemini_api_key:
        raise ValueError("GEMINI_API_KEY is required.")
    if not discord_webhook_url:
        raise ValueError("DISCORD_WEBHOOK_URL is required.")
    if mode not in {"morning", "eod"}:
        raise ValueError("MODE must be 'morning' or 'eod'.")

    return Config(
        gemini_api_key=gemini_api_key,
        discord_webhook_url=discord_webhook_url,
        mode=mode,
        tz_name=tz_name or "Europe/Berlin",
    )


def build_prompt(mode: str, date_str: str) -> str:
    template = MORNING_PROMPT if mode == "morning" else EOD_PROMPT
    return template.format(date=date_str)


def generate_report(cfg: Config, prompt: str) -> str:
    client = genai.Client(api_key=cfg.gemini_api_key)
    response = client.models.generate_content(
        model=cfg.model,
        contents=prompt,
        tools=[types.Tool(google_search=types.GoogleSearch())],
        config=types.GenerateContentConfig(
            temperature=0.3,
        ),
    )
    if not response or not response.text:
        raise RuntimeError("Gemini returned an empty response.")
    return response.text.strip()


def chunk_message(text: str, limit: int = 1900) -> List[str]:
    if len(text) <= limit:
        return [text]

    chunks: List[str] = []
    paragraphs = text.split("\n\n")
    current = ""

    def push_current() -> None:
        nonlocal current
        if current:
            chunks.append(current)
            current = ""

    for para in paragraphs:
        if len(para) > limit:
            lines = para.splitlines()
            for line in lines:
                if len(line) > limit:
                    raise ValueError("A single line exceeds the Discord limit.")
                if not current:
                    current = line
                elif len(current) + 1 + len(line) <= limit:
                    current = f"{current}\n{line}"
                else:
                    push_current()
                    current = line
            push_current()
            continue

        if not current:
            current = para
        elif len(current) + 2 + len(para) <= limit:
            current = f"{current}\n\n{para}"
        else:
            push_current()
            current = para

    push_current()
    return chunks


def post_to_discord(webhook_url: str, messages: Iterable[str]) -> None:
    for message in messages:
        response = requests.post(webhook_url, json={"content": message}, timeout=30)
        response.raise_for_status()


def main() -> None:
    cfg = load_config()
    tz = ZoneInfo(cfg.tz_name)
    date_str = datetime.now(tz=tz).strftime("%Y-%m-%d")
    prompt = build_prompt(cfg.mode, date_str)
    report = generate_report(cfg, prompt)
    messages = chunk_message(report)
    post_to_discord(cfg.discord_webhook_url, messages)


if __name__ == "__main__":
    main()
