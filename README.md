<div align="center">

<img src="static/logo.svg" alt="TaskFlow logo" width="84">

# TaskFlow

**Team task management, shipped to Microsoft Azure by two independent CI/CD pipelines.**

[![CI](https://github.com/ZiaUrRehman2327/taskflow-devops/actions/workflows/ci.yml/badge.svg?event=pull_request)](https://github.com/ZiaUrRehman2327/taskflow-devops/actions/workflows/ci.yml)
[![CD](https://github.com/ZiaUrRehman2327/taskflow-devops/actions/workflows/cd.yml/badge.svg)](https://github.com/ZiaUrRehman2327/taskflow-devops/actions/workflows/cd.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-pipeline-D24939?logo=jenkins&logoColor=white)
![Azure](https://img.shields.io/badge/Azure-App%20Service-0078D4?logo=microsoftazure&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

[Live app](https://zia-taskflow-cc.azurewebsites.net) ·
[Docker Hub](https://hub.docker.com/r/ziaur123/taskflow) ·
[Report a bug](../../issues/new?template=bug_report.md)

<img src="docs/screenshots/dashboard.png" alt="TaskFlow dashboard" width="900">

</div>

---

## About

TaskFlow is a lightweight project and task tracker for small teams. It was built for the
**Cloud Computing course project** to demonstrate the full journey of software from a
developer laptop to a public cloud: Git and GitHub collaboration, automated tests,
Docker packaging, Docker Hub publishing, and automated deployment to **Azure App Service**
through **Jenkins** and **GitHub Actions**.

## Features

| Module | Highlights |
|---|---|
| **Dashboard** | KPI cards, completion ring, open work by priority, upcoming deadlines, recent activity |
| **Tasks** | Create with description, priority, due date, project and assignee; status tabs; inline status change; overdue flags; delete |
| **Projects** | Colour-labelled project cards with live progress bars |
| **Team** | Member cards with avatars, roles and workload (assigned / open / done) |
| **Operations** | `/health` JSON endpoint, `/api/tasks` JSON API, custom 404 page, deployed version shown in the UI |

- Task search by title

<table>
<tr>
<td><img src="docs/screenshots/tasks.png" alt="Tasks"></td>
<td><img src="docs/screenshots/projects.png" alt="Projects"></td>
</tr>
<tr>
<td><img src="docs/screenshots/team.png" alt="Team"></td>
<td align="center"><img src="docs/screenshots/mobile.png" alt="Mobile view" width="220"></td>
</tr>
</table>

## Architecture

```mermaid
flowchart LR
  Dev[Developer] -->|git push / PR| GH[GitHub]
  GH -->|push event| GHA[GitHub Actions]
  GH -->|webhook / Poll SCM| JK[Jenkins in Docker]
  GHA -->|push gha-sha| DH[(Docker Hub)]
  JK -->|push jenkins-N| DH
  GHA -->|deploy - OIDC| AZ[Azure App Service<br/>Linux container]
  JK -->|deploy - service principal| AZ
  AZ -->|pull image| DH
  U[Users] -->|HTTPS| AZ
  AZ --> MON[Azure Monitor<br/>metrics, logs, health check]
```

More diagrams (Jenkins and GitHub Actions pipelines): [`docs/diagrams.md`](docs/diagrams.md).

## Tech stack

| Layer | Technology |
|---|---|
| Application | Python 3.12, Flask 3, Jinja2, SQLite, Gunicorn |
| Testing | pytest (17 automated tests) |
| Version control | Git, GitHub (Issues, Projects, Pull Requests, code review) |
| Container | Docker (`python:3.12-slim`, non-root user, health check) |
| Registry | Docker Hub |
| CI/CD 1 | Jenkins (Jenkinsfile, 8 stages) running locally in Docker |
| CI/CD 2 | GitHub Actions (`ci.yml` + `cd.yml`) with Azure OIDC login |
| Cloud | Azure App Service (Linux, Web App for Containers, Free F1) |
| Monitoring | Azure Monitor metrics, Log stream, App Service Health check |

## Getting started

### Run locally
```bash
python -m venv venv
venv\Scripts\activate            # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py                    # http://localhost:5000
python -m pytest -v tests        # run the test suite
```

### Run with Docker
```bash
docker build --build-arg APP_VERSION=v1 -t taskflow:v1 .
docker run -d --name taskflow -p 8000:5000 -e APP_ENV=docker-local taskflow:v1
# open http://localhost:8000
```

### Configuration
| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `5000` | Port Gunicorn listens on |
| `APP_ENV` | `production` (Docker) | Environment name shown in the UI |
| `APP_VERSION` | set at build time | Image tag shown in the UI and `/health` |
| `SECRET_KEY` | random per start | Signs flash messages; set a fixed value in Azure |
| `DB_PATH` | `/tmp/taskflow.db` | SQLite database file |
| `SEED_DEMO_DATA` | `true` | Insert sample projects, members and tasks on first start |
| `WEBSITES_PORT` | - | Azure only: tells App Service the container port (`5000`) |

## CI/CD pipelines

| | GitHub Actions | Jenkins |
|---|---|---|
| File | `.github/workflows/ci.yml`, `.github/workflows/cd.yml` | `Jenkinsfile` |
| Trigger | Push, Pull Request, manual (rollback) | GitHub webhook / Poll SCM, manual (rollback) |
| Stages | Test → Build & push image → Deploy → Verify | Checkout → Install → Build → Test → Docker build → Push → Deploy → Verify |
| Image tag | `gha-<commit>` | `jenkins-<build>` |
| Azure auth | OpenID Connect (no stored secret) | Service principal in Jenkins Credentials |

Both pipelines deploy the **same image repository to the same Azure Web App**. The sidebar
and footer show which pipeline deployed the running version. To roll back, run either pipeline
manually with an older image tag.

## Project structure

```
taskflow-devops/
├── app.py                    # Flask application (4 modules + health/API)
├── templates/                # Jinja2 pages, layout, icons, macros
├── static/                   # CSS design system, logo, favicon
├── tests/test_app.py         # pytest suite
├── Dockerfile                # container image
├── Jenkinsfile               # Jenkins pipeline
├── jenkins/                  # local Jenkins (Dockerfile + docker-compose)
├── .github/workflows/        # GitHub Actions CI and CD
├── .github/ISSUE_TEMPLATE/   # issue templates
└── docs/                     # diagrams and screenshots
```

## Author

<table>
  <tr>
    <td align="center" width="140">
      <a href="https://github.com/ZiaUrRehman2327">
        <img src="https://github.com/ZiaUrRehman2327.png" width="96" alt="Zia Ur Rehman"><br>
        <sub><b>Zia Ur Rehman</b></sub>
      </a>
    </td>
    <td>
      <b>Zia Ur Rehman</b> · BS Data Science<br>
      Institute of Management Sciences (IMSciences), Peshawar<br><br>
      Designed and delivered this project end to end: the Flask application and automated tests,
      Docker image, Azure App Service hosting, the Jenkins and GitHub Actions CI/CD pipelines,
      release scenarios (deploy, failed test, new release, rollback) and Azure monitoring.<br><br>
      <a href="https://github.com/ZiaUrRehman2327">GitHub</a>
    </td>
  </tr>
</table>

| | |
|---|---|
| **Course** | Cloud Computing |
| **Project** | Mandatory Course Project, Group A |
| **Supervisor** | Sir Ijaz Ullah |
| **Institute** | Institute of Management Sciences, Peshawar |

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and Pull Request workflow.

## License

[MIT](LICENSE)
> Last automated deployment test: Jenkins Poll SCM trigger.
