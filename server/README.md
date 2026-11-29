# Download service

Optional online adapter (not used by the v4 extension): from the repository root, run `python server/start_online.py`. Requires Python 3.11+, Node.js 22+. The launcher downloads a pinned, checksum-verified Cloudflare tunnel client on Windows. The first run installs `server/requirements.txt` into `.tools/server-vendor`; no global Python packages are changed. Stop the foreground launcher with Ctrl+C to terminate the service/tunnel it started.

For local use only:

```powershell
python -m pip install --target .tools/server-vendor -r server/requirements.txt
python server/app.py
```

Open http://127.0.0.1:8765 and enter the generated key from `.tools/service-state/access-key.txt`. The extension accepts this local address as well.

For temporary HTTPS use, run `python server/start_online.py`. The current address and private convenience link are written under `.tools/service-state`. `--no-open` suppresses opening a browser. Keep the service running; tunnel domains can rotate. The launcher uses Cloudflare's free Quick Tunnel, not a purchased hosting plan.

For permanent hosting, install Python and Node on an always-on machine, install the pinned requirements, run app.py under a process supervisor, and reverse-proxy its loopback port through HTTPS. Set UNIFETCH_STATE to a private writable directory; optionally set UNIFETCH_API_KEY to a strong secret and give clients that value. The convenience launcher reads the generated key file and is intended for the default local configuration. No server credentials are committed.

The API is intentionally single-owner and single-job. It is not a public anonymous downloader or a multi-tenant production service. /health is public; /rpc and /file/{job-id} require Authorization: Bearer <key>. Files expire after roughly 30 minutes while running. Existing temporary directories after a crash may be removed manually when the service is stopped.

Run `python -m unittest discover -s server -p test_service.py -v` for deterministic auth, URL/format validation, file access and failure cleanup checks. No live YouTube requests are used by these tests.
