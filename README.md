<p align="center">
  <img src="docs/logo.svg" alt="University System logo" width="120" />
</p>

<h1 align="center">University System</h1>

<p align="center">
  <b>Full-stack university management platform</b><br/>
  Roles and academic structure · timetable generation · QR attendance · grading · push notifications · complete audit trail
</p>

<p align="center">
  <a href="https://github.com/eliotlastdance00-art/University_system/actions/workflows/frontend-ci.yml"><img src="https://github.com/eliotlastdance00-art/University_system/actions/workflows/frontend-ci.yml/badge.svg" alt="Frontend CI/CD" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/MySQL-8-4479A1?logo=mysql&logoColor=white" alt="MySQL 8" />
  <img src="https://img.shields.io/badge/Redis-arq%20worker-DC382D?logo=redis&logoColor=white" alt="Redis + arq" />
  <img src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black" alt="React 19" />
  <img src="https://img.shields.io/badge/Docker-compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license" /></a>
</p>

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-auth-flow">Auth</a> •
  <a href="#-getting-started">Getting started</a> •
  <a href="#-roles">Roles</a> •
  <a href="Arhitecture.md">Architecture docs</a>
</p>

## 📌 At a glance

| | |
|---|---|
| **Backend** | FastAPI (async) · 18 routers · ~130 endpoints · raw SQL over `aiomysql`, no ORM |
| **Frontend** | React 19 + Vite · 31 pages across 4 role dashboards · Turkmen and English UI |
| **Data** | MySQL 8 schema + versioned SQL migrations · Redis for background jobs |
| **Security** | Argon2 hashing · email OTP second factor · JWT access + revocable refresh tokens · RBAC guards |
| **Delivery** | Docker Compose (API, web, MySQL, Redis) · GitHub Actions CI · tag → GHCR image + GitHub Release |

## ✨ Features

| | Area | What it does |
|---|---|---|
| 👤 | **Users & roles** | Admin, dean, teacher and student accounts linked to faculty, department and section |
| 🏛 | **Academic structure** | Faculties → departments → programs → cohorts → sections, plus academic years |
| 📚 | **Curriculum** | Subjects and teacher ↔ subject ↔ section assignments |
| 🗓 | **Timetable generation** | A background worker generates timetable **drafts**; the admin reviews and applies them. Teacher conflicts are checked before a slot is saved |
| ✅ | **Attendance** | Per-lesson attendance, including **QR check-in** with 256-bit random tokens that rotate every 30 seconds |
| 📊 | **Grading** | Scores per student, subject and assignment, with role-scoped views |
| 🔔 | **Notifications** | Firebase Cloud Messaging push plus an in-app notification log |
| 🕵️ | **Audit trail** | Every change records the actor and the before/after state, inside the same DB transaction |
| 📈 | **Dashboards** | A separate dashboard for each role: admin, dean, teacher, student |

## 🏗 Architecture

```mermaid
flowchart TB
    subgraph Client
        W[React 19 SPA<br/>role-based routes]
    end
    subgraph API[FastAPI]
        M[RequestContext middleware → CORS] --> R[Router<br/>HTTP + validation]
        R --> S[Service<br/>business rules + audit log]
        S --> P[Repository<br/>raw SQL]
    end
    W -- "JSON over HTTPS<br/>Authorization: access token" --> M
    P --> DB[(MySQL 8)]
    S -- enqueue job --> Q[(Redis)]
    Q --> K[arq worker<br/>timetable generation]
    K --> DB
    S -- push --> F[Firebase Cloud Messaging]
```

Every domain under `app/` repeats the same layout, and the layers never cross:

```
app/<domain>/
├── router.py       HTTP layer: path operations, dependencies (thin)
├── service.py      business logic, owns the transaction, writes the audit log
├── repository.py   raw parameterised SQL, no business logic
├── schemas.py      Pydantic request/response models
└── exceptions.py   domain-specific errors
```

**Routers never touch SQL, repositories never raise HTTP errors, and services own the transaction boundary.** Details: [Arhitecture.md](Arhitecture.md).

## 🔐 Auth flow

```mermaid
sequenceDiagram
    participant C as Client
    participant A as /auth
    C->>A: POST /login (email, password)
    A-->>C: otp_token HttpOnly cookie, OTP sent by email
    C->>A: POST /verify-otp (code)
    A-->>C: access_token + refresh_token
    C->>A: POST /refresh (when the access token expires)
    A-->>C: new access_token
    C->>A: POST /logout
    A-->>C: refresh token revoked server-side
```

Send the access token as the raw `Authorization` header value (no `Bearer ` prefix; see [Arhitecture.md § 4](Arhitecture.md#4-auth--authorization)).

## 🚀 Getting started

### With Docker Compose

```bash
git clone https://github.com/eliotlastdance00-art/University_system.git
cd University_system
cp .env.example .env            # fill in DB / JWT / SMTP / Firebase values
docker compose up --build
```

### Manual setup

**Backend**

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env

mysql -u root -p -e "CREATE DATABASE university_system CHARACTER SET utf8mb4"
mysql -u root -p university_system < database/schema.sql
for f in database/migrations/*.sql; do mysql -u root -p university_system < "$f"; done

uvicorn app.main:app --reload
```

| Endpoint | URL |
|---|---|
| 🩺 Health check | `GET http://localhost:8000/` |
| 📘 Swagger UI | `http://localhost:8000/docs` |
| 📗 ReDoc | `http://localhost:8000/redoc` |
| 🔌 API base path | `/University_system/v1` |

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173 (add it to ALLOWED_ORIGINS)
```

## 👥 Roles

| Role | Access |
|---|---|
| 🛡 `admin` | Full control: users, academic structure, assignments, timetable, attendance, grades |
| 🎓 `dean` | Faculty-level oversight |
| 👨‍🏫 `teacher` | Own lessons, schedule, attendance and grading |
| 🧑‍🎓 `student` | Own dashboard, timetable, assignments, grades and attendance |

The role is embedded in the JWT and enforced on both sides: server-side by dependency guards in `app/core/dependencies.py`, client-side by protected, nested routes.

## 🔄 CI/CD

| Workflow | Trigger | What it does |
|---|---|---|
| `frontend-ci.yml` | every push / PR | oxlint with a warning ratchet · i18n and route verification · Vite build · bundle-size budget · backend syntax and pyflakes report · frontend image build |
| `release.yml` | tag `v*.*.*` | runs the gate, pushes the image to GHCR and publishes a GitHub Release |

## 📁 Project structure

```
app/            FastAPI backend, one folder per domain (auth, users, academic, notifications, ...)
app/worker.py   arq background worker (Redis)
database/       SQL schema and migrations
frontend/       React SPA (admin / dean / teacher / student)
Docker/         backend and frontend Dockerfiles
docs/           audit, roadmap and test log
```

## 🗺 Status

Active development. Known gaps and the next steps are tracked in [Arhitecture.md § 7](Arhitecture.md#7-known-gaps--recommended-next-steps) and [docs/ROADMAP.md](docs/ROADMAP.md).

## 🤝 Contributing

See [Contributing.md](Contributing.md) for the module convention every domain follows and how to add a new one. Security issues: [SECURITY.md](SECURITY.md).

---

<p align="center"><sub>Built by <a href="https://github.com/eliotlastdance00-art">Osman</a> · Need a backend or an admin system like this? <a href="https://www.fiverr.com/s/zAzbLoe">Hire me on Fiverr</a></sub></p>
