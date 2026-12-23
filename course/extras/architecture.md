# Architecture and governance notes

This demo keeps the application intentionally small so the focus stays on the SDLC and on GitHub Copilot features rather than on framework complexity.

## Application shape

- `src/app.py` contains the Flask application factory and the demo routes.
- `src/utils.py` contains simple helpers used by the API.
- `tests/test_app.py` proves that the demo is testable and easy to extend.

## SDLC mapping

### Planning
- Copilot Chat helps generate user stories, acceptance criteria and issue breakdowns.
- The demo story in `/api/stories` can be used as a live example.

### Development
- Inline completion is shown while editing the Flask app or utilities.
- Copilot Chat can produce the route implementation, helper functions and tests.

### Code review
- `pull_request_template.md` guides the structure of the PR description.
- `CODEOWNERS` routes reviews by path and extension.
- The PR governance workflow enforces PR hygiene checks.

### CI/CD
- `ci.yml` runs lint, tests and build on `push` and `pull_request`.
- `cd.yml` shows `workflow_dispatch`, `schedule` and `push` handling.
- `reusable-deploy.yml` demonstrates `workflow_call`, inputs, outputs and secrets.
- `needs:` and job `outputs:` show cross-job handoffs.

### Security
- Copilot Autofix can be shown after a code scanning alert appears.
- The demo emphasizes reviewing the fix before applying it.

### Agent Mode / Workspace
- The demo can ask Copilot to update `src/`, `tests/` and `docs/` together.
- This is ideal for tasks that require a plan, execution and verification across multiple files.

## Governance settings to configure in the repository

These items are part of the demo story and should be enabled in GitHub repository settings when the repo is used live:

- **Branch protection** on the main branch:
  - required reviews: 2,
  - dismiss stale reviews,
  - require status checks to pass,
  - require linear history,
  - restrict pushes.
- **Status checks**:
  - `lint`,
  - `test`,
  - `build`,
  - `pr-title`,
  - `linked-issue`,
  - `pr-size`.
- **Environments**:
  - `staging` with required reviewers and optional wait timer,
  - `production` with stricter reviewers, wait timer and deployment branch restrictions.
- **Deployment branches**:
  - allow `main` for production deployments,
  - allow feature or release branches only where appropriate for staging previews.

## Suggested presenter note

If the audience asks where these rules live, point out that GitHub Actions enforces checks while repository settings enforce review and environment policy.