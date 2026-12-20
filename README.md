# YouTube Auto Shorts

The GitHub Actions workflow creates and uploads one vertical Hindi motivation
Short every day at 00:30 UTC. It can also be started manually from the
repository's **Actions → Daily Shorts → Run workflow** page. Each run selects
the day's quote and metadata deterministically and adds the date to the title
and description.

## One-time setup

The workflow needs YouTube OAuth credentials stored as GitHub Actions secrets:

1. In Google Cloud Console, enable **YouTube Data API v3** and create an OAuth
   client ID and client secret.
2. Authorize that OAuth client for the
   `https://www.googleapis.com/auth/youtube.upload` scope and obtain an OAuth
   **refresh token**. Use an account that owns or manages the target YouTube
   channel.
3. In this repository, open **Settings → Secrets and variables → Actions** and
   create these repository secrets:
   - `YT_CLIENT_ID` — OAuth client ID from Google Cloud Console.
   - `YT_CLIENT_SECRET` — matching OAuth client secret.
   - `YT_REFRESH_TOKEN` — refresh token authorized for YouTube uploads.

Do not put these credentials in source files or commit them. After the secrets
are set, scheduled runs upload publicly; the successful Actions run includes a
direct video link in its summary. The workflow fails with an explicit message
if a secret is missing or YouTube rejects the OAuth credentials.
