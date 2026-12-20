# Contributing to TaskFlow

## Workflow
1. Pick or create a **GitHub Issue** and assign it to yourself.
2. Move the card to **In Progress** on the project board.
3. Create a branch from `main`:
   `git switch main && git pull && git switch -c feature/<short-name>`
4. Commit with clear messages, e.g. `feat: add task search (#3)`, `fix: ...`, `docs: ...`, `ci: ...`, `test: ...`.
5. Run tests before pushing: `python -m pytest -v tests`
6. Push and open a **Pull Request** into `main` (the PR template will guide you).
7. CI must be green and one teammate must **approve** before merging.
8. After merge, both CD pipelines (GitHub Actions and Jenkins) deploy to Azure automatically.

## Rules
- Never commit passwords, tokens or cloud credentials. Use GitHub Secrets / Jenkins Credentials.
- Never push directly to `main`; always use a Pull Request.
