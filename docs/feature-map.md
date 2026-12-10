# Feature map

Every feature a user can reach, in the user's words. Each row marked reached
was run for real on 2026-12-09 from a clean checkout (`moviecon` from a
`.[dev,jobs,redis,postgresql]` install, `HOME` pointed at an empty directory,
no API keys, `moviecon serve --port <p>` for the API). `$B` is
`http://127.0.0.1:<p>/api/v1`; `$S` is `examples/sample_screenplay.fountain`.

## Command line (`moviecon`)

| Feature | Where | How to reach it | How to check it works |
|---|---|---|---|
| See the version | CLI | `moviecon version` | Prints `Movie Conceptualizer v0.1.0` |
| Parse a screenplay | CLI | `moviecon parse $S` | Table shows 6 scenes, 4 characters, 4 locations, 1.0 page |
| Run the whole pipeline on a screenplay | CLI | `moviecon pipeline $S -o ./out` | Writes `./out/script.json`. Without an API key it still prints "Pipeline Complete" with all counts 0 and exits 0 (see "Seen while mapping") |
| Check the database version | CLI | `moviecon db status` | Prints `Schema version: 9` |
| Migrate the database | CLI | `moviecon db migrate` | Prints `Database migrated to version: 9` |
| Back up the database | CLI | `moviecon db backup -o b.sqlite` | Prints `Backup created: b.sqlite` and the file exists |
| Start the API server | CLI | `moviecon serve --port 8000` | `curl localhost:8000/health` returns `"status":"healthy"` |

## Web API

| Feature | Where | How to reach it | How to check it works |
|---|---|---|---|
| Read the service banner | `GET /` | open in a browser or `curl` | JSON with name, version, links to docs |
| Check the service is healthy | `GET /health` | `curl` | `"status":"healthy"` with rate-limit and job backends |
| Check the rate-limit backend | `GET /health/redis` | `curl` | `"status":"not_configured"` with no Redis set |
| Check the job queue | `GET /health/jobs` | `curl` | `"status":"not_configured","backend":"inprocess"` |
| See request metrics | `GET /metrics` | `curl` | JSON with request counts and job totals |
| Browse the API docs | `GET /docs`, `/redoc`, `/openapi.json` | open in a browser | Page or schema loads (200); the pages pull assets from a CDN |
| See whether sign-in is required | `GET $B/auth/status` | `curl` | `"auth_required":false` by default |
| Sign up | `POST $B/auth/register` | JSON `username` (3+ chars), `email`, `password` | 201 with the new user |
| Sign in (JSON) | `POST $B/auth/login` | JSON `username`, `password` | 200 with `access_token` and `refresh_token`; wrong password gives 401 |
| Sign in (form) | `POST $B/auth/token` | form `username`, `password` | 200 with tokens |
| Create a project | `POST $B/projects` | JSON `{"title": "..."}` | 201 with an `id` |
| List projects | `GET $B/projects` | `curl` | `projects` contains the new project |
| Open one project | `GET $B/projects/{id}` | `curl` | 200 with `status: created` |
| Delete a project | `DELETE $B/projects/{id}` | `curl -X DELETE` | 204, then `GET` returns 404 |
| Upload a screenplay as text | `POST $B/projects/{id}/script` | JSON `content`, `format: fountain` with the text of `$S` | 201, `scene_count` 6, title "THE LAST SUNRISE" |
| Upload a screenplay file | `POST $B/projects/{id}/script/upload` | multipart `file=@$S` | 201, `scene_count` 6 |
| Upload a screenplay file in the background | `POST $B/projects/{id}/script/upload/async` | multipart `file=@$S` | 202 with a `job_id` |
| Watch a project's progress | `GET $B/projects/{id}/status` | `curl` | After an upload, `status: parsed` |
| List background jobs | `GET $B/jobs` | `curl` | `{"items":[],"total":0}` on a fresh database |
| Export shot list / storyboard / analysis before any exist | `GET $B/projects/{id}/export/{shotlist,storyboard,analysis}` | `curl` | 404 "No ... has been generated" |

## Seen while mapping (not fixed here)

- `moviecon pipeline` without an API key prints "Pipeline Complete" with zero
  scenes analyzed and exits 0, where `analyze`, `shots` and `storyboard` stop
  with `APIKeyNotFoundError`.
- `GET $B/projects/{id}/script` and `POST $B/projects/{id}/script/parse`
  return 500 after a successful upload (`ScriptResponse` validation error in
  the server log).
- `GET $B` (`/api/v1`) returns 500.
- `POST $B/projects/{id}/analyze` returns a bare 500 with no key, not a
  message that a key is missing.
- `moviecon db *` fails with a traceback when `~/.movie-conceptualizer`
  cannot be created.

## Not reached

These exist but were not run: they need a live model key, extra system
packages, or credentials this run does not have.

| Feature | Where | Why not reached |
|---|---|---|
| Analyze a screenplay | `moviecon analyze`, `POST $B/projects/{id}/analyze` | needs `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` |
| Generate a shot list | `moviecon shots`, `POST $B/projects/{id}/shots` | needs a model key |
| Generate storyboard prompts | `moviecon storyboard`, `POST $B/projects/{id}/storyboard` | needs a model key |
| Run the full pipeline through the API | `POST $B/projects/{id}/generate` | needs a model key |
| Upload a PDF screenplay (OCR) | `POST $B/projects/{id}/script/upload` | needs the `pdf` extra, tesseract and poppler |
| Export a finished shot list, storyboard or analysis | `GET $B/projects/{id}/export/*` | nothing to export without a model run |
| Refresh or revoke a session; see who I am | `POST $B/auth/refresh`, `POST $B/auth/logout`, `GET $B/auth/me` | not run |
| Change a user's role; assign project owners | `POST $B/auth/users/{id}/role`, `POST $B/projects/{id}/owner`, `POST $B/projects/owner/bulk-assign` | admin only, not run |
| Job admin: retry, dead letters, purge, audit, metrics | `$B/jobs/*` | answer 401 without an admin token; not run |
| Redis-backed limits and queue | `/health/redis`, `/health/jobs` with Redis set | no Redis in the sandbox |
