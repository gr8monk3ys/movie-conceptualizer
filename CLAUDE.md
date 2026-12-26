# Movie Conceptualizer — project conventions

AI filmmaking pipeline: Fountain/FDX/PDF screenplay → scene analysis → shot
list → storyboard prompts, via CLI (`moviecon`) and a FastAPI service.

## How we work

`.claude/settings.json` loads four plugins from the `lorenzos-claude-code`
marketplace (gr8monk3ys/skills), in every clone and every cloud session. Use
them every time, not only when one happens to trigger:

- **Matt Pocock's skills** (`mattpocock-skills`) for the engineering process:
  `grilling` before building something new, `tdd` for any behaviour change,
  `diagnosing-bugs` for bugs, `code-review` before calling work done and `pr`
  for the PR body. Prefer them over overlapping skills from other plugins.
- **Ponytail** is always on: the simplest code that works, no unrequested
  abstractions or dependencies. Run `ponytail-review` on the diff before
  opening a PR and cut what the task didn't need.
- **Plan first:** anything bigger than a quick fix starts as a one-page plan
  in `docs/plans/` (skill `plan-first`), then a fresh context builds from it.
- **Prove it:** a failing test first, `./scripts/verify` green, and the change
  seen running, with desktop and phone screenshots for UI (skill `prove-it`).
  Set up what is missing yourself; stop only for a credential, API key or device.
- **Merging:** a green PR merges itself through the merge gate once
  `./scripts/verify` is green and the Claude review passed its head. Register
  the repo in orchestrator's `repos.yml` with `allow_reviewed: true`.
- **Secrets:** `.claude/settings.json` denies reading `.env` files and keys
  (examples and templates stay readable). Ask for a value; never work around
  the rule with a shell command.
- **Personal notes** go in `CLAUDE.local.md` (gitignored).
- **Tests:** `./scripts/verify` is the one gate: `make check` (ruff check,
  ruff format check, mypy, pytest with the coverage gate), the same four gates
  CI runs. A hook runs it before a session can finish and won't let it end
  while it fails. Never skip, weaken or delete a test to get it green.

## Commands

```bash
pip install -e ".[dev,jobs,redis,postgresql]"   # full dev install
make check                                       # all four gates below, in CI order
pytest -q                                        # run tests
ruff check src tests scripts                     # lint
ruff format --check src tests scripts            # formatting gate
mypy src                                         # strict, whole tree
```

CI (`.github/workflows/ci.yml`) gates on exactly those four commands on
Python 3.11 and 3.12. All four must be clean before any push.

## Non-obvious constraints

- **ruff is pinned** (`ruff==0.9.10` in the dev extra) to match the
  `ruff-pre-commit` rev in `.pre-commit-config.yaml`. The org `precommit`
  workflow runs that hook over the whole repo, including `scripts/`. Bump
  the pin and the hook rev together, never separately.
- **mypy is strict with zero per-module escapes.** The pydantic plugin is
  enabled; `prop-decorator` is disabled (false positive on
  `@computed_field` + `@property`). Untyped third-party deps are listed in
  the `ignore_missing_imports` override in `pyproject.toml`.
- **Test-suite ordering contract:** `tests/test_jobs_admin.py` must be the
  FIRST suite to import `movie_conceptualizer.api.*`. Several api modules
  freeze env config into module constants at import time, and that suite
  applies its env via `importlib.reload`. Consequences for new test files:
  never import the api at module level (lazy-import inside fixtures), name
  API-touching test files so they sort after `test_jobs_admin.py`, and key
  any `dependency_overrides` by the exact callables the route module holds
  (e.g. `routes.export.get_project_store`), not re-imported ones.
- **Two model layers exist on purpose:** `models/` (core + analysis) is the
  pipeline's source of truth; `api/schemas.py` and
  `storage/repositories.py` define parallel request/persistence models.
  The two `type: ignore[arg-type]` sites in `api/dependencies.py` mark
  that seam. Don't add a third copy.
- **MockWorkflow is dev-only.** `get_workflow()` raises if
  `MOVIECON_WORKFLOW_BACKEND=mock` outside `MOVIECON_DEV_MODE`. Tests use
  the mock, or the `provider` fixture in `tests/conftest.py`: a local stand-in
  for the model APIs that the real agents talk to. Nothing here has called a
  live model (needs an API key) — treat agent-touching changes accordingly.
- **Default models live in `agents/base.py` only.** Temperature is sent only
  when a caller sets it, because current models reject it.
- **Known duplication (open debt):** the CLI drives the LangGraph pipeline
  (`workflows/pipeline.py`) while the API drives its own orchestration
  (`api/dependencies.RealWorkflow` + `api/generation_service.py`). If you
  change one flow, check the other.

## Repo facts

- CodeQL was removed deliberately: code scanning requires GHAS, which is
  unavailable on this private repo. Don't re-add it without GHAS.
- Semgrep runs `--config auto` with two SQL audit rules excluded as
  documented false positives (the storage layer is fully parameterized via
  `_param()`/`_params()` placeholders).
- PDF export is real (`api/pdf_export.py`, ReportLab); JSON and PDF come
  from the same export payloads.

## Agent skills

### Issue tracker

GitHub Issues on `gr8monk3ys/movie-conceptualizer`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles, label string equal to role name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
