# Deployment

## Private demo host

Install Python 3.12+, create a dedicated OS account and persistent directory, and clone an authorized template copy. The starter binds to the host loopback interface. For remote workshop display or development, use an authenticated SSH tunnel such as `ssh -N -L 8080:127.0.0.1:8080 account@your-private-host` from your own workstation. Open `http://127.0.0.1:8080` there.

Set a generated operator key in your process environment and start the app under the dedicated account. The app reads environment variables directly. `.env.example` documents names and is not automatically loaded.

```sh
export BOB_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 app.py --db data/bob.sqlite3
```

For synthetic fixtures, use `--demo --db data/demo.sqlite3`. For a service account or scheduler, restrict environment files to the operator and configure a same-user restart policy. Keep independent databases and credentials per implementation. Back up a live database with SQLite's online backup mechanism or while the process and scheduler are stopped. Restore only into a separate test path first.

### Audio and SIP

Open the browser simulator and try a registered local dictation engine if the browser offers **Speak request**. Grant microphone access only for this local origin if you want to try dictation. Text mode is always available. **Play voice reply** uses a registered local synthesis voice when available. The voice reply button never selects a remote voice.

Live SIP and OpenAI are separate adapters. A future inbound adapter would connect a tenant-scoped SIP trunk to a LiveKit room, pass an approved business profile to a Realtime agent, and hand validated intake or callback requests to a private operator queue. This template includes the workflow simulator. It does not provision, connect or route live calls.


## Optional provider configuration

[LiveKit pricing](https://livekit.com/pricing). Separate live setup would need a LiveKit project or self-hosted deployment, LiveKit credentials, an OpenAI API key and an approved SIP trunk and number. Treat any call data and consent requirements separately.

## Known limitations

The assistant uses deterministic routing. Browser audio depends on local recognition and synthesis support. Live AI, telephony, call transfer, speech accuracy and latency need a separate implementation and validation.
