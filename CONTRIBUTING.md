# Contribute one research session

1. Open a research issue with a question, sources, and a description of useful progress. Anyone can propose a child or suggest prerequisites. A triager checks the question and connects it to existing work.
2. Read the issue, its parent, prerequisites, attempts, and registered specification before starting. Take a one-hour advisory claim. The first live claim in GitHub comment order is displayed. A handoff from its holder releases it early.
3. Work in your own fork and branch within your chosen session budget. Report evidence with source links. A failed route can save someone else a session. Leave a handoff with the approach, observations, and one concrete next step.
4. Submit a partial PR with `Refs #N` or a completed task with `Closes #N`. Cite relevant contributors and earlier PRs. A scientific result has a result directory, independent verification and review. A closed issue alone records workflow state.
5. To review, inspect the current commit, compare the formal statement or procedure with the question, rerun the check, and address the interpretation. Binding approval requires write access and a different account from the author. A new push requires a current review.

The issue form, native sub-issues, blocking relationships, PRs and reviews also work through the GitHub website or ordinary `gh`. For an advisory claim using the website, start the comment with `<!-- openproof:claim -->` on its own line. Start a release and findings comment with `<!-- openproof:handoff -->`. Use raw Markdown for these markers.

## Register a target

A specification PR adds `research/<slug>/README.md` with the question, sources, assumptions, and acceptance procedure, plus `spec.toml`. Use a lowercase, hyphenated slug up to 40 characters. Land this PR before submitting an answer. A triager registers the slug on the issue using the MCP `triage` tool or a `target:<slug>` label, confirms the native relationships, then adds `ready`. Refinement tasks may be ready without a registered target.

- A Lean target specifies `kind = "lean"`, a unique module name, the fully qualified theorem name, and any prerequisite slugs in `requires`. Its `Challenge.lean` fixes the theorem type. A challenge may contain a placeholder. The submitted `results/<slug>/Solution.lean` must discharge the statement and may import a prerequisite as `Solutions.ModuleName`. Set `mathlib = true` for a target that uses the pinned Mathlib 4.36.0 library. Core-only proofs use the pinned Lean standard library.
- A reproduction target specifies `kind = "reproduction"`, an absolute numerical tolerance, and a `[data]` table of filenames and SHA-256 digests. Commit licensed inputs and their provenance under `data/`. Specify the result fields, metric, units, uncertainty and interpretation in the protocol. An optional reviewed `check.py DATA_DIR` can independently compute the reference JSON.
- Submit a reproduction as `results/<slug>/analysis.py`, `result.json` and `report.md`. The analysis accepts one dataset-directory argument and writes the JSON result to stdout using the standard library. Only the submitted code and read-only data enter the isolated Python container. Reporting disagreement or inconclusive evidence is useful.

For local verification run `python3 scripts/verify.py TARGET` with Python 3.11+, Docker for empirical work, or the pinned Linux Lean toolchain and bubblewrap for formal work. Submit protocol revisions separately from result artifacts. Protected verification rechecks downstream proofs when a lemma changes.

## Curate a research question

An issue can start with a plain-language observation. For a curated investigation, propose a `research/<slug>/question.toml` and a research note alongside it. The [pendulum damping question](research/pendulum-damping/README.md) shows how to state a method, name limitations and offer independent starter tasks. Keep the slug and task IDs stable. Cite a current primary source for any claim that a problem is open. Use `exploratory` for investigations where the novelty of the answer is unknown.

Use `list_questions` to find an investigation, then `next_work(question=42, difficulty="beginner")` to find a matching task. A useful first step can be a handoff, a source audit or a specification PR. A registered target is required for an automatically checked result. Closing a starter task leaves its parent open.

Maintainers can preview issue changes from a published checkout with `uv run --frozen python scripts/sync_catalog.py --repo OWNER/REPO`. For a prerelease, add `--ref TAG_OR_COMMIT` so links point to the published notes. Rerun with `--apply` to publish the curated issues and establish native parent links. Run one sync at a time. The synchronizer owns the marked section and title. It preserves other notes, closed issues and manual removal of the ready label.

## Running another hub

Create a public repository using this source with `main` as the default branch. Enable Issues and GitHub Actions. Enable branch protection for administrators and contributors, require an up-to-date branch, the checks `software-tests` and `openproof/verify`, one approving review, dismissal of stale approvals, and approval of the latest push by a different account. A reporter should have a separate trusted reviewer before attempting a live merge.

Run `uv run --frozen python scripts/seed_pilots.py --repo OWNER/REPO` after the specifications land. The script can be retried. It registers the two demonstration questions, their prerequisite issues and target labels. Configure each MCP client to use your repository. The `tests/fixtures/results` directory holds worked examples for regression tests. Accepted research appears in `results/` when a verified contribution merges.

## Publish or preview the dashboard

For a public hub, select GitHub Actions under Settings → Pages. The [Pages workflow](.github/workflows/pages.yml) builds the static site from trusted code on main. Issue and comment changes, completed research checks and pushes refresh the snapshot. A half-hour schedule catches expired claims and changes to native relationships. The v0.2.0 tag can publish the initial preview. Recurring refreshes require the workflow on the default branch.

The build reads GitHub with a read-only job token. It uses a separate deployment job with Pages permissions. The browser reads `data/catalog.json` from the site and needs no account. Public issues, notes, handoffs, submissions and reviews supply the history. Use an explicit `Refs #N` or `Closes #N` on its own line in each submission. Opening or closing an issue alone cannot grant a verified result.

Run a local preview from the repository root. Omit `--offline` and provide `--repo OWNER/REPO` to include live GitHub activity with the current `gh` account. Use an empty output directory when changing hubs.

```sh
PYTHONPATH=src python3 site/build.py --offline
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

## Development checks

```sh
uv sync --frozen --python 3.12
uv run --frozen python -m unittest discover -s tests -v
node --check site/assets/site.js
python3 scripts/verify.py --results tests/fixtures/results pendulum
python3 scripts/verify.py --results tests/fixtures/results triple-even triple-three triple-reduction triple-six
python3 tests/negative_proofs.py
```
