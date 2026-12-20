# Diagrams (paste each block into https://mermaid.live to export PNG)

## System architecture
```mermaid
flowchart LR
  Dev[Developer laptop<br/>VS Code + Git] -->|git push / PR| GH[GitHub repo<br/>taskflow-devops]
  GH -->|push event| GHA[GitHub Actions<br/>ubuntu runner]
  GH -->|webhook / Poll SCM| JK[Jenkins in Docker<br/>on laptop]
  GHA -->|docker push gha-sha| DH[(Docker Hub<br/>user/taskflow)]
  JK -->|docker push jenkins-N| DH
  GHA -->|az webapp config container set<br/>OIDC login| AZ[Azure App Service<br/>Linux F1 - zia-taskflow-cc]
  JK -->|az webapp config container set<br/>service principal| AZ
  AZ -->|pulls image| DH
  User[Users / browser] -->|HTTPS| AZ
  AZ --> MON[Azure Monitor<br/>metrics, log stream, health check]
```

## Jenkins pipeline
```mermaid
flowchart LR
  A[Checkout] --> B[Install deps] --> C[Build] --> D[Test pytest] --> E[Docker build] --> F[Push to Docker Hub] --> G[Deploy to Azure] --> H[Verify /health]
  D -- test fails --> X[Pipeline FAILED<br/>no image, no deploy]
```

## GitHub Actions pipeline
```mermaid
flowchart LR
  P[Push / PR] --> CI[ci.yml: test + docker build check]
  M[Push to main] --> T[Job 1: Test] --> BP[Job 2: Build and push image] --> DP[Job 3: Azure OIDC login, deploy, verify]
  R[Manual run with rollback_tag] --> DP
```
