# Render free-tier deployment (synthetic demo only)

The hosted entry point automatically replays the original synthetic demonstration on every new process. SQLite is in memory, and the demo token is supplied by Render as an environment secret. Do not send real persona data, Worklet 1 user recordings, or personal information to this version. All runtime changes are lost on restarts, deployments, or sleep. The full neural stack is not deployed. Existing offline benchmark data remains unchanged.

## Deploy

1. Push the entire Git repository, including its existing history, to an empty private GitHub repository named `prism-memory` on `main`. Authorize Render to access it. The included `render.yaml` is a free web service Blueprint in Singapore. No paid resource is included.
2. In the Render dashboard, choose **New > Blueprint**, select the repository and `main`, and deploy. Alternatively use **New > Web Service**, Python runtime, Free plan, and the following settings:

| Setting | Value |
| --- | --- |
| Build | `pip install -r requirements-render.txt && pip install --no-deps -e .` |
| Start | `python -m prism_memory.render_host` |
| Health check path | `/healthz` |
| Python | `PYTHON_VERSION=3.13.5` |
| Workers | One (configured in code) |
| Secret | `PRISM_DEMO_TOKEN`: randomly generated, at least 32 ASCII characters |
| Threads | `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1` |
| API budget | `API_SPEND_LIMIT_USD=0` |

3. After deployment, open the actual service URL, which redirects to `/demo`. Paste the `PRISM_DEMO_TOKEN` from Render's Environment page into the demo token field. Treat the token as a password; never commit it, embed it in the URL, or paste it in a public monitor. `/docs` provides the API reference; authenticated endpoints accept the token as a Bearer token. The hosted app refuses all other user IDs.
4. Check `GET /healthz`. It must return HTTP 200, `status: ok`, `mode: synthetic-demo`, and `storage: ephemeral`. A SQLite connection failure produces 503. Render automatically restarts a running instance after prolonged health-check failures. No secret is required or returned by the health endpoint.

## Keep the service warm

Render's own health checks are for recovery, not a guarantee against free-tier idle sleep. Render documents that external incoming requests can keep a free service active. Configure an independent HTTP uptime monitor (for example, UptimeRobot) against the actual service's HTTPS `/healthz` URL with a five-minute interval. Do not send a bearer token or any personal data to that monitor. Enable outage notifications. A cold start can take around a minute; allow a generous response timeout or retries. A monitor must run outside Render: an internal timer cannot run when the service is asleep.

An alternative is the included standard-library script, on an independent, continuously running computer:

```powershell
python scripts/keepalive.py https://YOUR-ACTUAL-SERVICE.onrender.com --interval 300
```

Use `--once` to check the endpoint and exit. The script verifies JSON health, logs failures and retries with bounded backoff; it does not request redeploys or paid resources. It is not active until started. Render performs process restarts when the service is unhealthy. A regular request also wakes a sleeping service.

One continuously running free instance uses 720 hours in a 30-day month or 744 in a 31-day month, close to the 750 shared free hours per workspace. Other free web services may exhaust the allowance. Neither a keep-alive nor a health check overrides Render's quotas, suspension, infrastructure maintenance, or arbitrary restarts. Guaranteed always-on service requires an appropriate paid plan or another host. Do not purchase one without authorization.

## Local verification

The deployment entry point uses the `PORT` environment variable and binds to `0.0.0.0`. For a local smoke test (use synthetic data only), set `PRISM_DEMO_TOKEN` to a strong temporary value, set `PORT=10000`, install the Render requirements, and run `python -m prism_memory.render_host`. The same configured token works after a restart; the canonical synthetic story is reconstructed.

## Deployment status

The Render configuration and local hosted-mode tests are included. A remote deployment and external uptime-monitor activation have not occurred: the current session cannot create the required GitHub repository or call Render service creation. Do not treat the example service URL as a live URL. A clean dependency installation on Render and free-tier resource fit still need verification.

Official references: https://render.com/docs/free ; https://render.com/docs/health-checks ; https://render.com/docs/blueprint-spec ; https://render.com/docs/web-services ; https://render.com/articles/do-render-apps-sleep-or-have-cold-starts
