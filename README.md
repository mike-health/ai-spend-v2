# AI Spend Intelligence Dashboard

Unified visibility across all AI subscriptions, API usage, and spend.

## One-Time Setup (15 minutes)

### 1. Clone and configure

```bash
git clone https://github.com/YOUR_USERNAME/ai-spend-dashboard.git
cd ai-spend-dashboard
cp .env.example .env.local
```

Edit `.env.local` and fill in:
- `GOOGLE_CLIENT_ID` — from Google Cloud Console
- `GOOGLE_CLIENT_SECRET` — from Google Cloud Console
- `NEXTAUTH_SECRET` — any random 32-character string
- `NEXTAUTH_URL` — `http://localhost:3000` for local, your Vercel URL for production
- `AUTHORIZED_EMAILS` — comma-separated list of emails allowed to log in
- `ADMIN_EMAIL` — your email (gets full access; others get read-only)

### 2. Deploy to Vercel

1. Push this repo to GitHub
2. Go to vercel.com → New Project → Import your repo
3. Add all environment variables from `.env.example` in Vercel dashboard
4. Deploy

### 3. Update Google OAuth

After Vercel gives you a URL (e.g. `https://ai-spend-xyz.vercel.app`):

Go to [Google Cloud Console → Credentials](https://console.cloud.google.com/apis/credentials)
→ Edit your OAuth client → Add:
- Authorized JavaScript origins: `https://your-app.vercel.app`
- Authorized redirect URIs: `https://your-app.vercel.app/api/auth/callback/google`

### 4. First run

1. Visit your Vercel URL → Sign in with Google
2. Go to **Settings** → Add your Anthropic and OpenAI API keys
3. Click **Run Scan Now** to discover subscriptions from Gmail
4. Click **Refresh** on the Overview to pull live API data

## Module Map

| Module | Location | Responsibility |
|---|---|---|
| Auth | `/lib/auth/` | Google OAuth, role assignment |
| Config Store | `/lib/config/` | Read/write config.json in Google Drive |
| Gmail Scanner | `/lib/gmail/` | Multi-account receipt scanning |
| Subscription Registry | `/lib/subscriptions/` | Sub schema, payment parsing |
| API Connectors | `/lib/connectors/` | Anthropic, OpenAI live usage |
| Alert Engine | `/lib/alerts/` | Threshold checks, email alerts |
| Data Aggregator | `/lib/aggregator/` | Unified snapshot generation |
| Dashboard UI | `/app/` | All pages and API routes |

## Adding a New API Service

1. Copy `/lib/connectors/anthropic.ts`
2. Rename and update the endpoint
3. Register it in `/lib/connectors/index.ts`
4. Add the API key field in `/app/settings/page.tsx`

## Cron Schedule (Vercel)

- `/api/refresh` — every hour (pulls API usage)
- `/api/scan` — every 6 hours (scans Gmail for new receipts)

## Access Control

- `ADMIN_EMAIL` — full access including Settings
- All other `AUTHORIZED_EMAILS` — read-only (Overview, Subscriptions, API Usage)
