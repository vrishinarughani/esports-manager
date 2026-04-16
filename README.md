# 🎮 E-Sports Tournament Manager

A full-stack database application for managing e-sports teams, players, tournaments, and match statistics.

**Stack:** PostgreSQL · FastAPI · Vanilla HTML/JS · Chart.js

---

## Project Structure

```
esports-manager/
├── schema.sql       # PostgreSQL table definitions
├── seed.py          # Populates DB with fake data
├── main.py          # FastAPI backend (all endpoints)
├── dashboard.html   # Frontend dashboard
└── README.md
```

---

## Setup Instructions

### 1. Prerequisites

- Python 3.9+
- PostgreSQL installed and running

### 2. Create the Database

```bash
psql -U postgres
CREATE DATABASE esports_db;
\q
```

### 3. Run the Schema

```bash
psql -U postgres -d esports_db -f schema.sql
```

### 4. Install Python dependencies

```bash
pip install fastapi uvicorn psycopg2-binary python-jose[cryptography] passlib[bcrypt] faker
```

### 5. Update DB credentials

In both `seed.py` and `main.py`, update the `DB_CONFIG` dict:

```python
DB_CONFIG = {
    "dbname":   "esports_db",
    "user":     "postgres",
    "password": "YOUR_PASSWORD",   # ← change this
    "host":     "localhost",
    "port":     5432,
}
```

### 6. Seed the Database

```bash
python seed.py
```

This inserts:
- 6 games, 60 teams, 300 players
- 20 tournaments, 200 matches, 2000 match stats
- 120 standings records, 40 sponsors

### 7. Run the API

```bash
uvicorn main:app --reload
```

API docs available at: **http://localhost:8000/docs**

### 8. Open the Dashboard

Open `dashboard.html` directly in your browser.

Login credentials:
- **Username:** `admin`
- **Password:** `admin123`

---

## API Endpoints Summary

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/token` | Login — get JWT token |
| GET/POST/DELETE | `/games` | Manage games |
| GET/POST/PUT/DELETE | `/teams` | Manage teams |
| GET/POST/PUT/DELETE | `/players` | Manage players |
| GET/POST/PUT/DELETE | `/matches` | Manage matches |
| GET | `/analytics/standings` | Tournament leaderboard |
| GET | `/analytics/top-players` | Top players by kills |
| GET | `/analytics/prize-distribution` | Prize money by team |
| GET | `/analytics/tournament-summary` | KPI summary |
| GET | `/analytics/tournaments` | All tournaments (for filter) |

---

## Dashboard Features

- **KPI Cards** — Total tournaments, matches, players, teams, prize pool
- **Bar Chart** — Top 10 players by total kills
- **Donut Chart** — Prize distribution by team
- **Standings Table** — Ranked leaderboard with wins/losses/points
- **Tournament Filter** — Dropdown to filter all data by tournament
- **CRUD Panel** — Add/delete teams and players directly from the UI
- **Manual Refresh** — Button to re-fetch all data

---

## Refresh Strategy

Manual refresh is used because tournament data only changes after matches conclude (not in real-time). A manual refresh button keeps the dashboard lightweight and avoids unnecessary API polling.
