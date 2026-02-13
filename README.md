# crypto-intel-bot

Twice per day, GitHub Actions generates a structured crypto trading intelligence report using Google Gemini with Search grounding and posts it to Discord via webhook.

## Setup

1) Create a Discord webhook URL (see below).
2) Get a Gemini API key (see below).
3) Add GitHub secrets:
   - `DISCORD_WEBHOOK_URL`
   - `GEMINI_API_KEY`
4) Enable GitHub Actions in your repo.

## Create a Discord webhook

1) Open your Discord server and channel.
2) Channel Settings → Integrations → Webhooks → New Webhook.
3) Copy the webhook URL.
4) Add it as the `DISCORD_WEBHOOK_URL` GitHub secret.

## Get a Gemini API key

1) Go to Google AI Studio.
2) Create an API key.
3) Add it as the `GEMINI_API_KEY` GitHub secret.

## Add GitHub Secrets

1) Repo → Settings → Secrets and variables → Actions.
2) New repository secret:
   - `DISCORD_WEBHOOK_URL`
   - `GEMINI_API_KEY`

## Workflows and schedules

The workflows live in:
- `/.github/workflows/morning.yml`
- `/.github/workflows/eod.yml`

Cron is in UTC (winter time conversions):
- Morning: 07:30 Europe/Berlin → `30 6 * * *` UTC
- End of day: 22:05 Europe/Berlin → `5 21 * * *` UTC

### Adjust for DST

GitHub cron uses UTC. When Europe/Berlin switches to DST (UTC+2), update cron times to keep local times consistent:
- Morning 07:30 CEST → `30 5 * * *` UTC
- End of day 22:05 CEST → `5 20 * * *` UTC

## Local testing

1) Create a virtual env and install deps:
   - `python3.11 -m venv .venv`
   - `source .venv/bin/activate`
   - `pip install -r requirements.txt`
2) Run:
   - `DISCORD_WEBHOOK_URL="..." GEMINI_API_KEY="..." MODE=morning python intel.py`
   - `DISCORD_WEBHOOK_URL="..." GEMINI_API_KEY="..." MODE=eod python intel.py`

Optional:
- Set `TZ` (default `Europe/Berlin`).

## Security best practices

- Never commit secrets to the repository.
- Use GitHub Secrets for `DISCORD_WEBHOOK_URL` and `GEMINI_API_KEY`.
- Rotate keys periodically and on suspected compromise.
- Keep the webhook private; treat it like a password.

## Notes

- The bot is fully serverless and runs only in GitHub Actions.
- Messages are chunked to stay below Discord limits.
- Errors fail loudly and stop the workflow.
