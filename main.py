"""
E-Sports Tournament Manager — FastAPI Backend

Requirements:
    pip install fastapi uvicorn psycopg2-binary python-jose[cryptography] passlib[bcrypt] python-dotenv

Run:
    uvicorn main:app --reload

Docs:
    http://localhost:8000/docs
"""

from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
import pathlib
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
import hashlib
import psycopg2
import psycopg2.extras
import os

# ── App setup ──────────────────────────────────────────────
app = FastAPI(title="E-Sports Tournament Manager", version="1.0.0")

@app.middleware("http")
async def add_cors_header(request: Request, call_next):
    if request.method == "OPTIONS":
        response = JSONResponse(content={})
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "*"
        return response
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    return response

# ── JWT Config ─────────────────────────────────────────────
SECRET_KEY = "esports-secret-key-change-in-production"
ALGORITHM  = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def simple_hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

DEMO_USER = {
    "username": "admin",
    "hashed_password": simple_hash("admin123")
}

# ── DB Connection ───────────────────────────────────────────
DB_CONFIG = {
    "dbname":   "esports_db",
    "user":     "postgres",
    "password": "admin123",
    "host":     "localhost",
    "port":     5432,
}

def get_db():
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = False
    try:
        yield conn
    finally:
        conn.close()


# ── Auth helpers ────────────────────────────────────────────
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


# ── Pydantic Models ─────────────────────────────────────────

class GameCreate(BaseModel):
    name: str
    genre: Optional[str] = None
    platform: Optional[str] = None
    publisher: Optional[str] = None

class TeamCreate(BaseModel):
    name: str
    country: Optional[str] = None
    coach: Optional[str] = None
    founded_year: Optional[int] = None
    game_id: Optional[int] = None

class TeamUpdate(BaseModel):
    name: Optional[str] = None
    country: Optional[str] = None
    coach: Optional[str] = None

class PlayerCreate(BaseModel):
    name: str
    username: str
    team_id: Optional[int] = None
    role: Optional[str] = None
    age: Optional[int] = None
    nationality: Optional[str] = None

class PlayerUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    team_id: Optional[int] = None

class TournamentCreate(BaseModel):
    name: str
    game_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    prize_pool: Optional[float] = None
    location: Optional[str] = None

class MatchCreate(BaseModel):
    tournament_id: int
    team1_id: int
    team2_id: int
    match_date: Optional[datetime] = None
    winner_team_id: Optional[int] = None
    stage: Optional[str] = None

class MatchUpdate(BaseModel):
    winner_team_id: Optional[int] = None
    stage: Optional[str] = None


# ── Auth Endpoints ──────────────────────────────────────────

@app.post("/token", tags=["Auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login to get a JWT access token. Use username: admin, password: admin123"""
    if form_data.username != DEMO_USER["username"] or \
       simple_hash(form_data.password) != DEMO_USER["hashed_password"]:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    token = create_access_token({"sub": form_data.username})
    return {"access_token": token, "token_type": "bearer"}


# ── Games ───────────────────────────────────────────────────

@app.get("/games", tags=["Games"])
def get_games(conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM games ORDER BY game_id")
    return cur.fetchall()

@app.post("/games", tags=["Games"], status_code=201)
def create_game(game: GameCreate, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "INSERT INTO games (name, genre, platform, publisher) VALUES (%s,%s,%s,%s) RETURNING *",
        (game.name, game.genre, game.platform, game.publisher)
    )
    conn.commit()
    return cur.fetchone()

@app.delete("/games/{game_id}", tags=["Games"])
def delete_game(game_id: int, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor()
    cur.execute("DELETE FROM games WHERE game_id=%s RETURNING game_id", (game_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Game not found")
    conn.commit()
    return {"message": "Game deleted"}


# ── Teams ───────────────────────────────────────────────────

@app.get("/teams", tags=["Teams"])
def get_teams(game_id: Optional[int] = None, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    if game_id:
        cur.execute("SELECT * FROM teams WHERE game_id=%s ORDER BY team_id", (game_id,))
    else:
        cur.execute("SELECT * FROM teams ORDER BY team_id")
    return cur.fetchall()

@app.post("/teams", tags=["Teams"], status_code=201)
def create_team(team: TeamCreate, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "INSERT INTO teams (name, country, coach, founded_year, game_id) VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (team.name, team.country, team.coach, team.founded_year, team.game_id)
    )
    conn.commit()
    return cur.fetchone()

@app.put("/teams/{team_id}", tags=["Teams"])
def update_team(team_id: int, team: TeamUpdate, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "UPDATE teams SET name=COALESCE(%s,name), country=COALESCE(%s,country), coach=COALESCE(%s,coach) WHERE team_id=%s RETURNING *",
        (team.name, team.country, team.coach, team_id)
    )
    result = cur.fetchone()
    if not result:
        raise HTTPException(status_code=404, detail="Team not found")
    conn.commit()
    return result

@app.delete("/teams/{team_id}", tags=["Teams"])
def delete_team(team_id: int, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor()
    cur.execute("DELETE FROM teams WHERE team_id=%s RETURNING team_id", (team_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Team not found")
    conn.commit()
    return {"message": "Team deleted"}


# ── Players ─────────────────────────────────────────────────

@app.get("/players", tags=["Players"])
def get_players(team_id: Optional[int] = None, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    if team_id:
        cur.execute("SELECT * FROM players WHERE team_id=%s ORDER BY player_id", (team_id,))
    else:
        cur.execute("SELECT * FROM players ORDER BY player_id")
    return cur.fetchall()

@app.post("/players", tags=["Players"], status_code=201)
def create_player(player: PlayerCreate, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute(
            "INSERT INTO players (name, username, team_id, role, age, nationality) VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
            (player.name, player.username, player.team_id, player.role, player.age, player.nationality)
        )
        conn.commit()
        return cur.fetchone()
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Username already exists")

@app.put("/players/{player_id}", tags=["Players"])
def update_player(player_id: int, player: PlayerUpdate, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "UPDATE players SET name=COALESCE(%s,name), role=COALESCE(%s,role), team_id=COALESCE(%s,team_id) WHERE player_id=%s RETURNING *",
        (player.name, player.role, player.team_id, player_id)
    )
    result = cur.fetchone()
    if not result:
        raise HTTPException(status_code=404, detail="Player not found")
    conn.commit()
    return result

@app.delete("/players/{player_id}", tags=["Players"])
def delete_player(player_id: int, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor()
    cur.execute("DELETE FROM players WHERE player_id=%s RETURNING player_id", (player_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Player not found")
    conn.commit()
    return {"message": "Player deleted"}


# ── Matches ─────────────────────────────────────────────────

@app.get("/matches", tags=["Matches"])
def get_matches(tournament_id: Optional[int] = None, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    query = """
        SELECT m.*, t1.name AS team1_name, t2.name AS team2_name, tw.name AS winner_name
        FROM matches m
        LEFT JOIN teams t1 ON m.team1_id = t1.team_id
        LEFT JOIN teams t2 ON m.team2_id = t2.team_id
        LEFT JOIN teams tw ON m.winner_team_id = tw.team_id
    """
    if tournament_id:
        cur.execute(query + " WHERE m.tournament_id=%s ORDER BY m.match_date DESC", (tournament_id,))
    else:
        cur.execute(query + " ORDER BY m.match_date DESC LIMIT 50")
    return cur.fetchall()

@app.post("/matches", tags=["Matches"], status_code=201)
def create_match(match: MatchCreate, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "INSERT INTO matches (tournament_id, team1_id, team2_id, match_date, winner_team_id, stage) VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
        (match.tournament_id, match.team1_id, match.team2_id, match.match_date, match.winner_team_id, match.stage)
    )
    conn.commit()
    return cur.fetchone()

@app.put("/matches/{match_id}", tags=["Matches"])
def update_match(match_id: int, match: MatchUpdate, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        "UPDATE matches SET winner_team_id=COALESCE(%s,winner_team_id), stage=COALESCE(%s,stage) WHERE match_id=%s RETURNING *",
        (match.winner_team_id, match.stage, match_id)
    )
    result = cur.fetchone()
    if not result:
        raise HTTPException(status_code=404, detail="Match not found")
    conn.commit()
    return result

@app.delete("/matches/{match_id}", tags=["Matches"])
def delete_match(match_id: int, conn=Depends(get_db), user=Depends(get_current_user)):
    cur = conn.cursor()
    cur.execute("DELETE FROM matches WHERE match_id=%s RETURNING match_id", (match_id,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="Match not found")
    conn.commit()
    return {"message": "Match deleted"}


# ── Analytics Endpoints ──────────────────────────────────────

@app.get("/analytics/standings", tags=["Analytics"])
def get_standings(tournament_id: Optional[int] = None, conn=Depends(get_db), user=Depends(get_current_user)):
    """Tournament standings leaderboard — used in dashboard points table."""
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    query = """
        SELECT s.*, t.name AS team_name, t.country, tn.name AS tournament_name
        FROM standings s
        JOIN teams t ON s.team_id = t.team_id
        JOIN tournaments tn ON s.tournament_id = tn.tournament_id
    """
    if tournament_id:
        cur.execute(query + " WHERE s.tournament_id=%s ORDER BY s.points DESC", (tournament_id,))
    else:
        cur.execute(query + " ORDER BY s.points DESC LIMIT 20")
    return cur.fetchall()

@app.get("/analytics/top-players", tags=["Analytics"])
def get_top_players(limit: int = 10, conn=Depends(get_db), user=Depends(get_current_user)):
    """Top players by total kills — used in dashboard bar chart."""
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT p.name, p.username, p.role, t.name AS team_name,
               SUM(ms.kills) AS total_kills,
               SUM(ms.deaths) AS total_deaths,
               SUM(ms.assists) AS total_assists,
               ROUND(AVG(ms.score)::numeric, 2) AS avg_score
        FROM match_stats ms
        JOIN players p ON ms.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        GROUP BY p.player_id, p.name, p.username, p.role, t.name
        ORDER BY total_kills DESC
        LIMIT %s
    """, (limit,))
    return cur.fetchall()

@app.get("/analytics/prize-distribution", tags=["Analytics"])
def get_prize_distribution(tournament_id: Optional[int] = None, conn=Depends(get_db), user=Depends(get_current_user)):
    """Prize money distribution by team — used in dashboard pie chart."""
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    query = """
        SELECT t.name AS team_name, SUM(s.prize_won) AS total_prize
        FROM standings s
        JOIN teams t ON s.team_id = t.team_id
    """
    if tournament_id:
        cur.execute(query + " WHERE s.tournament_id=%s GROUP BY t.name ORDER BY total_prize DESC", (tournament_id,))
    else:
        cur.execute(query + " GROUP BY t.name ORDER BY total_prize DESC LIMIT 10")
    return cur.fetchall()

@app.get("/analytics/tournament-summary", tags=["Analytics"])
def get_tournament_summary(conn=Depends(get_db), user=Depends(get_current_user)):
    """KPI summary — total tournaments, matches, players, prize money."""
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT
            (SELECT COUNT(*) FROM tournaments)   AS total_tournaments,
            (SELECT COUNT(*) FROM matches)        AS total_matches,
            (SELECT COUNT(*) FROM players)        AS total_players,
            (SELECT COUNT(*) FROM teams)          AS total_teams,
            (SELECT COALESCE(SUM(prize_pool),0) FROM tournaments) AS total_prize_pool
    """)
    return cur.fetchone()

@app.get("/analytics/tournaments", tags=["Analytics"])
def get_tournaments(conn=Depends(get_db), user=Depends(get_current_user)):
    """List all tournaments — used to populate the dropdown filter."""
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT tournament_id, name, prize_pool, start_date, end_date FROM tournaments ORDER BY start_date DESC")
    return cur.fetchall()

@app.get("/dashboard", response_class=HTMLResponse)
def serve_dashboard():
    html_path = pathlib.Path(__file__).parent / "dashboard.html"
    return HTMLResponse(content=html_path.read_text(), status_code=200)
