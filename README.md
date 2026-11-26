# TaskPilot AI

**TaskPilot AI** is a full-stack Generative AI task extraction and management platform that converts unstructured messages (group chats, meeting notes, emails, and announcements) into structured, validated, actionable tasks using a locally hosted **Ollama (`qwen2.5:3b`)** model, **FastAPI**, **SQLite**, and **React**.

---

## Architecture

```text
User
  │
  ▼
React Frontend (Vite + Axios + Lucide React)
  │  HTTP REST API (/api/*)
  ▼
FastAPI Backend (Pydantic + SQLAlchemy)
  │  Dynamic Local Date/Timezone Context + Dedicated System Prompt
  ▼
Local Ollama Server (qwen2.5:3b)
  │  Structured JSON Output
  ▼
Validation & Normalization Pipeline (JSON extraction, single repair retry, date guard)
  │
  ▼
SQLite Database (tasks table)
```

All LLM calls go exclusively through the FastAPI backend—the frontend never communicates directly with Ollama.

---

## Features Implemented

- **Unstructured Message Input**: Multi-paragraph paste area, quick example presets, character indicator, inline validation errors, loading state, and clear action.
- **Local LLM Task Extraction (`qwen2.5:3b`)**: Extracts `title`, `description`, `assigned_to`, `deadline`, `priority`, `category`, and `source_text`.
- **Strict Grounding & Validation**:
  - Dynamically injects the backend's current local date, timezone, and 7-day calendar lookup table.
  - Deterministically validates relative dates (`today`, `tomorrow`, weekday names) and suppresses guessed dates for ambiguous timeframes (`next week`, `soon`), preserving them for manual review.
  - Normalizes pronouns/non-person assignees (`I`, `me`, `everyone`, `someone`) to `null`.
  - Extracts JSON from raw/fenced output, performs one controlled repair retry if malformed, and rejects invalid output without writing corrupted rows to SQLite.
- **Interactive SaaS Dashboard**:
  - Sidebar navigation (`Dashboard`, `All Tasks`, `Pending`, `Completed`, `High Priority`) and live backend/Ollama health indicator.
  - Summary metric cards (`Total Tasks`, `Pending Tasks`, `Completed Tasks`, `High Priority`).
  - Search, category filtering, status toggling (`Pending` / `Completed`), modal editing (`PUT`), and confirmed deletion (`DELETE`).
- **SQLite Persistence**: Tasks persist across backend and browser restarts.

---

## Project Structure

```text
TaskPilot-AI/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── crud.py
│   │   ├── routes/
│   │   │   ├── health.py
│   │   │   └── tasks.py
│   │   ├── services/
│   │   │   ├── ollama_service.py
│   │   │   └── task_extractor.py
│   │   └── prompts/
│   │       └── extraction_prompt.txt
│   ├── tests/
│   │   └── test_extractor_and_api.py
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── vite.config.js
│   ├── nginx.conf
│   ├── package.json
│   └── Dockerfile
├── docs/
│   └── screenshots/
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## Prerequisites

1. **Python 3.12+**
2. **Node.js 20+** and **npm**
3. **Ollama** installed and running locally (`http://localhost:11434`)
4. **Qwen2.5:3B** model pulled locally:
   ```bash
   ollama pull qwen2.5:3b
   ```

---

## Local Setup & Execution

### 1. Start the Backend (FastAPI + SQLite)

```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Optional; defaults work out of the box
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- API base URL: `http://localhost:8000`
- Automatic Swagger docs: `http://localhost:8000/docs`

### 2. Start the Frontend (React + Vite)

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

- Frontend URL: `http://localhost:5173`
- Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Docker Setup (Optional)

Ensure Ollama is running on the host machine (`http://localhost:11434`) with `qwen2.5:3b` available, then run:

```bash
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API & Swagger: `http://localhost:8000/docs`

---

## Running Backend Tests

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## API Endpoint Documentation

### 1. Extract Tasks — `POST /api/tasks/extract`

**Request:**
```json
{
  "message": "Complete the AI assignment by Friday."
}
```

**Response (`200 OK`):**
```json
{
  "tasks": [
    {
      "id": 1,
      "title": "Complete AI assignment",
      "description": "Complete the AI assignment by Friday",
      "assigned_to": null,
      "deadline": "2026-11-27",
      "priority": "Medium",
      "category": "Assignment",
      "source_text": "Complete the AI assignment by Friday.",
      "status": "Pending",
      "created_at": "2026-11-26T10:37:08.323552",
      "updated_at": "2026-11-26T10:37:08.323552"
    }
  ]
}
```

### 2. Get All Tasks — `GET /api/tasks`
Optional query parameters: `status` (`Pending` | `Completed`), `priority` (`High` | `Medium` | `Low`), `category`. Returns an array of saved tasks.

### 3. Get Individual Task — `GET /api/tasks/{task_id}`
Returns the task with ID `task_id` or `404 Not Found`.

### 4. Update Task — `PUT /api/tasks/{task_id}`
Updates `title`, `description`, `assigned_to`, `deadline`, `priority`, `category`, and optional `status`.

### 5. Update Task Status — `PATCH /api/tasks/{task_id}/status`
```json
{
  "status": "Completed"
}
```

### 6. Delete Task — `DELETE /api/tasks/{task_id}`
Deletes the task from SQLite and returns confirmation (`{"message": "Task deleted successfully.", "id": 1}`).

### 7. Health Check — `GET /api/health`
Returns database connectivity, local Ollama reachability, configured model availability (`qwen2.5:3b`), and local timezone metadata.

---

## Sample Input Messages for Testing

1. **Multiple Tasks & Assignments:**
   > `Submit the AI assignment by Friday. Farhan will complete the model. Sara will prepare the report.`
2. **Missing Deadline:**
   > `Prepare the presentation for the project.`
3. **No Actionable Task (Greeting):**
   > `Hey everyone, hope you are doing well.`
4. **Relative Deadline:**
   > `Complete the database assignment tomorrow.`
5. **Ambiguous Responsibility:**
   > `Someone should check the report before submission.`

---

## Screenshots

- Dashboard & Extracted Tasks: `docs/screenshots/01_dashboard_extracted.png`
- Edit Task Modal: `docs/screenshots/02_edit_modal.png`
- Persisted State After Browser Refresh: `docs/screenshots/03_after_refresh_persisted.png`
- Responsive Mobile View: `docs/screenshots/04_mobile_responsive.png`
