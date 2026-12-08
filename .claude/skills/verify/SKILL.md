---
name: verify
description: Installs movie-conceptualizer, parses the sample screenplay with the moviecon CLI, then boots the FastAPI service and checks GET /health returns 200 healthy.
---

# Verify movie-conceptualizer

No API key is needed: parsing is offline and `/health` does not touch an LLM.

1. Install (same extras as CI; there is no lockfile):

   ```bash
   uv venv && uv pip install -e ".[dev,jobs,redis,postgresql]"
   ```

2. CLI check:

   ```bash
   .venv/bin/moviecon parse examples/sample_screenplay.fountain
   ```

   Expected: a table titled `THE LAST SUNRISE` with `Scenes 6`, `Characters 4`, `Locations 4`.

3. API check. `MOVIECON_DB_PATH` keeps SQLite out of `~/.movie-conceptualizer`; start, probe and stop in one command:

   ```bash
   MOVIECON_DEV_MODE=true MOVIECON_DB_PATH=$PWD/.venv/verify.db .venv/bin/moviecon serve --port 8000 >/dev/null 2>&1 & pid=$!
   for i in $(seq 40); do curl -fsS -o /dev/null localhost:8000/health && break; sleep 1; done
   curl -sS -w '\n%{http_code}\n' localhost:8000/health
   kill $pid
   ```

   Expected: `{"status":"healthy",...,"rate_limiting":{"backend":"memory"},"jobs":{"backend":"inprocess"}}` and `200`.

4. The `kill $pid` line above stops the server.

The `analyze`, `shots`, `storyboard` and `pipeline` commands call a real LLM and need `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`; do not use them for verification.
