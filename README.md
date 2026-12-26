# Twiggy Genie

Remote MCP food-ordering server (`/mcp`), Commerce API, and Genie web agent for **India AI Open Round 2**.

- **Repository:** https://github.com/kkrupaprafulla-code/twiggy-genie
- **Dataset:** `twiggy_genie_v1` (120 restaurants, 3,000 dishes, 40 sample intents)

## Quick Start

### Backend (FastAPI + Streamable HTTP MCP)

1. Open `backend` and create/activate `.venv`:
   - Windows PowerShell: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1`
2. Install dependencies: `pip install -r requirements.txt`
3. Seed SQLite from `data/twiggy_genie_v1`: `python scripts/seed.py`
4. Copy `backend/.env.example` to `backend/.env` and set `GEMINI_API_KEY` and `JWT_SECRET` (32+ chars).
5. Start the server: `uvicorn app.main:app --reload --port 8000`

### Frontend (React + Vite)

1. Open `frontend`.
2. Install dependencies: `npm install`
3. Run dev server: `npm run dev` (starts on `http://localhost:5173/`)

## Environment Variables (`backend/.env.example`)

- `GEMINI_API_KEY` — Gemini API key used by Genie
- `GROQ_API_KEY` — optional fallback key
- `JWT_SECRET` — JWT signing secret (32+ characters)
- `DATABASE_URL` — `sqlite:///./twiggy.db`

## Auth & Test Logins

- **Sign up / Log in:** `POST /api/auth/signup` and `POST /api/auth/login` (isolates carts, confirmations, and orders per user).
- **Eval test token:** `POST /api/eval/token` creates a fresh user for the requested profile and returns `{"token": "<jwt>"}`, usable as `Authorization: Bearer <jwt>` on `/api/*` and `/mcp`.
- **Example payload:** `{"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500}`

## MCP Tools (`/mcp`)

- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order` (returns a one-time, expiring confirmation ID)
- `place_order` (requires confirmation ID; requires `confirm_high_value=true` above ₹2,000)
- `track_order`
- `cancel_order`

## Evaluation (`backend/scripts/run_evals.py`)

Benchmarked 25 intents from `intents.json` with isolated `/api/eval/token` profiles:

| Run | Passed | Avg Tool Calls | Avg Latency | Notes |
| :--- | :---: | :---: | :---: | :--- |
| Baseline | 7 / 25 (28.0%) | 1.00 | 3.89s | Parsed raw dict strings; single shared profile |
| Fixed | 21 / 25 (84.0%) | 4.86 | 25.42s | Per-intent token + 5s pacing; 3x HTTP 500, 1x timeout |

## Feature Status

- **M1 Auth & Profile:** Done (JWT auth, `/api/eval/token`, per-user isolation)
- **M2 Commerce API:** Done (filters, Haversine ETA, closed-restaurant block, time-based lifecycle)
- **M3 MCP Server:** Done (`/mcp` Streamable HTTP, bearer auth, all 8 exact tools)
- **M4 Genie Web App:** Done (chat, tool-call traces, live cart panel; streaming, G2, and G3 not yet built)
- **M5 Guardrails:** Done (code-level diet, allergen, single-restaurant cart, confirmation lock, >₹2,000 check)
- **M6 Evals:** Done (`backend/scripts/run_evals.py` with before/after metrics)

## AI Usage Log

Used Gemini to scaffold FastAPI routes, MCP tool bindings, guardrail checks, and the React UI; manually verified multi-turn flows, fixed eval token isolation, and audited git history to exclude `.env` and SQLite files.