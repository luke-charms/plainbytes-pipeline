# YouTube API upload: setup notes (16 Dec 2026)

`youtube_upload.py` replaced the Zapier hand-off (Zapier's shared YouTube connection was throttled from 15 Dec).

- Google Cloud project: Lukas's own, YouTube Data API v3 enabled, OAuth consent screen External and **In production**
  (in "Testing", refresh tokens expire after 7 days and the script fails with exit 3 / invalid_grant).
- OAuth client: Web application, redirect URI https://developers.google.com/oauthplayground ; the refresh token was made in
  the OAuth Playground with scopes `youtube.upload` and `youtube.readonly`, signed in as the PlainBytes channel.
- Credentials live ONLY as environment variables on the scheduled task's cloud environment:
  `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` (optional `YT_EXPECTED_CHANNEL`, default PlainBytes).
  This repo is public: never commit them, never echo them.
- Hosts the environment must allow: oauth2.googleapis.com, www.googleapis.com.
- Check without uploading: `python3 youtube_upload.py --check`
- Quota: default 10,000 units/day and 100 videos.insert calls/day; one Short a day is far inside it.
- New token needed if: Lukas changes his Google password, revokes access, or the app goes back to Testing.
  Redo the OAuth Playground step and replace YT_REFRESH_TOKEN.
