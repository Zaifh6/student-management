# Student Management System

A small web application that is tested, packaged and deployed to Microsoft Azure by two independent CI/CD pipelines: Jenkins and GitHub Actions.

- **Live site:** https://student-mgmt-bbe3d3.azurewebsites.net (the first visit can take a minute, because the free plan sleeps when idle)
- **Docker image:** https://hub.docker.com/r/zaifh654321/student-management

## Features

- **Students:** add, edit, delete and search students.
- **Courses:** manage courses with credits and a seat limit, and see each class roster.
- **Enrolments and grades:** enrol students, record grades and calculate a credit-weighted GPA.
- **Dashboard:** totals and the largest courses.

Anyone can view the data. Only the administrator can change it.

## Technologies

| Purpose | Tool |
|---|---|
| Application | Python 3.13, Flask, SQLite |
| Tests and linting | pytest, Ruff |
| Container | Docker, Docker Hub |
| CI/CD | Jenkins, GitHub Actions |
| Hosting | Azure App Service (Linux container) |
| Infrastructure | Bicep |
| Monitoring | Azure Monitor, Application Insights |

## Run it locally

With Python 3.11 or newer:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
flask --app wsgi run --debug
```

Open http://localhost:5000 and sign in as `admin` with the password `admin`. These defaults work only in development. If port 5000 is busy, which is common on a Mac because of AirPlay, add `--port 5001`.

Run the checks that the pipelines run:

```bash
ruff check .
pytest
```

## Run it in Docker

```bash
cp .env.example .env               # then fill in SECRET_KEY and ADMIN_PASSWORD
docker build -t student-management .
docker run -d --name sms -p 8000:8000 --env-file .env student-management
docker logs -f sms                 # Ctrl+C to stop watching
docker stop sms && docker rm sms
```

Open http://localhost:8000.

## Settings

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Signs session cookies | Required in the container |
| `ADMIN_PASSWORD` | Administrator password | Required in the container |
| `ADMIN_USERNAME` | Administrator name | `admin` |
| `COOKIE_SECURE` | Send cookies only over HTTPS. `true` on Azure | `false` |
| `SEED_DEMO_DATA` | Add sample data to an empty database | `true` |
| `DATABASE_PATH` | SQLite file | `/data/app.db` in the container |
| `PORT` | Port the container listens on | `8000` |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Turns on Azure monitoring | Off |

Two addresses support the pipelines: `/health` reports whether the app and its database work, and `/version` reports which build is live.

## Known limitation

The database is a file inside the container, so every deployment or restart resets it to the sample data. That keeps the project free to host. A production system would use a managed database such as Azure Database for PostgreSQL.

## Project layout

```
app/                  Flask application
tests/                Automated tests
Dockerfile            Container image
Jenkinsfile           Jenkins pipeline
.github/workflows/    GitHub Actions: ci.yml and deploy.yml
jenkins/              Jenkins server and agent, configured from files
infra/                Azure resources (Bicep) and the script that creates them
scripts/              Checks that both pipelines share
docs/                 Setup, architecture, operations and team guides
```

## Documentation

- [Setup](docs/SETUP.md): connect GitHub, Docker Hub, Azure and Jenkins
- [Architecture](docs/ARCHITECTURE.md): diagrams, key concepts, and Jenkins compared with GitHub Actions
- [Runbook](docs/RUNBOOK.md): deployment scenarios, recovery, monitoring and common errors
- [Team guide](docs/TEAM-GUIDE.md): Git workflow, tasks and the merge conflict exercise
- [Technical report](docs/Technical-Report.docx): draft, with the diagrams in `docs/diagrams` and evidence in `docs/screenshots`
