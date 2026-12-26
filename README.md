\# Twiggy Genie — Remote MCP Food Ordering Agent



Order food safely over \*\*MCP (Streamable HTTP)\*\* or through \*\*Genie\*\*, Twiggy's web chat agent with visible tool-call traces and a live cart panel.



\## Local Setup



\### Backend (FastAPI + Remote MCP at `/mcp`)

&#x20;   cd backend

&#x20;   python -m venv .venv

&#x20;   .\\.venv\\Scripts\\Activate.ps1

&#x20;   pip install -r requirements.txt

&#x20;   python scripts/seed.py

&#x20;   cp .env.example .env   # add GEMINI\_API\_KEY and a 32+ char JWT\_SECRET

&#x20;   uvicorn app.main:app --reload --port 8000



\### Frontend (React + Vite)

&#x20;   cd frontend

&#x20;   npm install

&#x20;   npm run dev



\## Getting a Test Token (Automated Tests \& MCP Clients)

Create an isolated user profile and receive a Bearer token usable on both `/api/\*` and `/mcp`:



&#x20;   curl -X POST http://127.0.0.1:8000/api/eval/token \\

&#x20;     -H "Content-Type: application/json" \\

&#x20;     -d '{"diet": "veg", "allergens": \["peanuts"], "city": "Bengaluru", "budget": 500}'



Response:



&#x20;   {"token": "<jwt-bearer-token>"}



Pass `Authorization: Bearer <jwt-bearer-token>` to `/mcp` (Streamable HTTP) or any Commerce API endpoint.



\## MCP Tools (`/mcp`)

\- `search\_restaurants` — filter by city, cuisine, max ETA, open status

\- `get\_menu` — filters out user diet/allergen violations automatically

\- `add\_to\_cart` — enforces diet, allergen, open-restaurant, and single-restaurant cart rules

\- `view\_cart` — returns items, subtotal, and budget status

\- `preview\_order` — issues a one-time, expiring `confirmation\_id`

\- `place\_order` — requires a valid `confirmation\_id` (and `confirm\_high\_value=true` above ₹2,000)

\- `track\_order` — live time-based status (`PLACED -> ACCEPTED -> PREPARING -> OUT\_FOR\_DELIVERY -> DELIVERED`)

\- `cancel\_order` — cancels orders before `OUT\_FOR\_DELIVERY`



\## M6 Eval Results (`backend/scripts/run\_evals.py`)

Ran 25 sample intents from `twiggy\_genie\_v1/intents.json` end-to-end against isolated `/api/eval/token` users:



| Metric | Run 1 (Baseline) | Run 2 (Fixed) |

| :--- | :---: | :---: |

| Task Success | 7 / 25 (28.0%) | 21 / 25 (84.0%) |

| Avg Tool Calls | 1.00 | 4.86 |

| Avg Latency | 3.89s | 25.42s |

| Failures | 18 | 4 (3x Gemini free-tier 500/RPM, 1x 45s timeout) |



What changed between Run 1 and Run 2: Fixed `run\_evals.py` to extract the real intent message instead of raw JSON dict strings, created a fresh isolated `/api/eval/token` user per intent profile, and added a 5s pause + single retry to reduce Gemini free-tier rate-limit bursts.



\## Feature Status

\- \[x] M1: Auth \& per-user profile isolation (`/api/auth/signup`, `/api/auth/login`, `/api/eval/token`)

\- \[x] M2: Commerce API (filters, Haversine ETA, closed-restaurant block, time-based order lifecycle)

\- \[x] M3: Remote MCP server at `/mcp` with all 8 exact tools \& bearer auth

\- \[x] M4: Genie React web app with tool-call traces \& live cart panel

\- \[x] M5: Code-level guardrails (allergens, diet, closed restaurant, confirmation\_id lock, >₹2,000 re-confirm)

\- \[x] M6: Reproducible evals script (`backend/scripts/run\_evals.py`) with honest metrics



\## AI Usage Log

Used Gemini to scaffold FastAPI models, MCP server wiring, React UI, and guardrail checks; verified, debugged, and benchmarked locally against `twiggy\_genie\_v1`.

