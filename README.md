# Defendz public status page (status.defendzsoc.com)

Design board: **Status** (Public status page). Built 12 Dec 2026. Free, and outside AWS on purpose: it must stay up
when the console is down.

## How it works

- `check.py` runs on GitHub every 5 minutes (`.github/workflows/check.yml`). From outside AWS it checks:
  - the client portal opens (`https://console.defendzsoc.com/client`);
  - the agent door answers (`agent.defendzsoc.com:1514`, connect only, nothing sent);
  - the platform's own view of its parts (`/api/v1/health/status`, which names no client).
- It saves `data/status.json` (now) and `data/history.json` (checks per day, India time, 90 days).
- `index.html` shows the 5 parts of the board with 60-day bars, and `incidents.json` under "What went wrong recently".
- Nothing about any client is ever on this page.

States: **Running** · **Running late** (amber) · **Not working** (amber) · **Not connected yet** (grey; WhatsApp and
phone stay "not connected" until their keys are on the server, never shown as running).

## Founder: one-time setup (about 15 minutes)

1. GitHub → **New repository** → name `defendz-status`, **Public** (free Actions and Pages need a public repo; it
   holds only this folder: no code of the platform, no secrets, no client data).
2. Upload everything in this `status/` folder to the new repo's root, **including** the hidden `.github` folder,
   `CNAME`, `data/` and `incidents.json`.
3. Repo → Settings → **Actions → General**: allow actions; Workflow permissions **Read and write**.
4. Repo → **Actions** → "Check Defendz" → **Run workflow** once. `data/status.json` appears.
5. Repo → Settings → **Pages**: Source "Deploy from a branch", branch `main`, folder `/ (root)`.
   Custom domain `status.defendzsoc.com` → Save. Tick **Enforce HTTPS** when it becomes available.
6. GoDaddy DNS for defendzsoc.com → add **CNAME** `status` → `<your-github-account>.github.io`.

The platform must be deployed with the `/api/v1/health/status` endpoint first; until then the page shows the
platform parts as "Not working" (the portal and agent door checks still work).

## Team: writing "What went wrong recently"

Edit `incidents.json` in the GitHub website after a problem is fixed (SOC lead):

```json
[
  {"date": "2026-11-09", "what": "Threat intelligence updates were 6 hours late",
   "effect": "Monitoring was not affected. Rules used the previous day's list. Fixed at 14:10"}
]
```

Plain words, what clients felt, when it was fixed. **Never a client name, address, computer name or attack detail.**
Say what we saw, not more (AGENTS.md section 8: honest wording).

## Not built yet

- "Email me when something changes" (on the board): needs the email service and a place to keep sign-up addresses
  (personal data under DPDP). Planned for when client email sending is settled.

## Good to know

- GitHub may start the 5-minute check a few minutes late; the page says when the last check is more than 20 minutes old.
- GitHub pauses scheduled jobs in a repo with no activity for 60 days; the checker's own commits keep it active.
