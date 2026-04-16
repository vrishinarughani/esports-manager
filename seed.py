"""
E-Sports Tournament Manager — Seed Script
Populates the database with realistic fake data using Faker.

Requirements:
    pip install faker psycopg2-binary

Usage:
    python seed.py
"""

import random
from datetime import datetime, timedelta
from faker import Faker
import psycopg2

fake = Faker()

# ── DB connection — update these to match your local setup ──
DB_CONFIG = {
    "dbname":   "esports_db",
    "user":     "postgres",
    "password": "admin123",
    "host":     "localhost",
    "port":     5432,
}

# ── Seed data constants ──
GAMES = [
    ("Valorant",      "FPS",     "PC",      "Riot Games"),
    ("CS2",           "FPS",     "PC",      "Valve"),
    ("Dota 2",        "MOBA",    "PC",      "Valve"),
    ("League of Legends", "MOBA","PC",      "Riot Games"),
    ("PUBG",          "Battle Royale","PC", "Krafton"),
    ("Fortnite",      "Battle Royale","Multi","Epic Games"),
]

COUNTRIES = ["India", "USA", "Brazil", "South Korea", "Germany", "Australia", "France", "China"]
ROLES     = ["Duelist", "Support", "Controller", "Initiator", "Sniper", "Fragger", "IGL", "Flex"]
STAGES    = ["Group Stage", "Quarter-Final", "Semi-Final", "Final"]


def run_seed():
    conn = psycopg2.connect(**DB_CONFIG)
    cur  = conn.cursor()

    print("🎮 Seeding games...")
    game_ids = []
    for g in GAMES:
        cur.execute(
            "INSERT INTO games (name, genre, platform, publisher) VALUES (%s,%s,%s,%s) RETURNING game_id",
            g
        )
        game_ids.append(cur.fetchone()[0])

    print("👥 Seeding teams (60)...")
    team_ids = []
    for _ in range(60):
        cur.execute(
            "INSERT INTO teams (name, country, coach, founded_year, game_id) VALUES (%s,%s,%s,%s,%s) RETURNING team_id",
            (
                fake.company().split()[0] + " " + random.choice(["Esports","Gaming","FC","Squad","Club"]),
                random.choice(COUNTRIES),
                fake.name(),
                random.randint(2010, 2022),
                random.choice(game_ids),
            )
        )
        team_ids.append(cur.fetchone()[0])

    print("🕹️  Seeding players (300)...")
    player_ids = []
    used_usernames = set()
    for _ in range(300):
        username = fake.user_name()
        while username in used_usernames:
            username = fake.user_name() + str(random.randint(1, 999))
        used_usernames.add(username)
        cur.execute(
            "INSERT INTO players (name, username, team_id, role, age, nationality) VALUES (%s,%s,%s,%s,%s,%s) RETURNING player_id",
            (
                fake.name(),
                username,
                random.choice(team_ids),
                random.choice(ROLES),
                random.randint(17, 30),
                random.choice(COUNTRIES),
            )
        )
        player_ids.append(cur.fetchone()[0])

    print("🏆 Seeding tournaments (20)...")
    tournament_ids = []
    base_date = datetime(2022, 1, 1)
    for i in range(20):
        start = base_date + timedelta(days=i * 18)
        end   = start + timedelta(days=14)
        cur.execute(
            "INSERT INTO tournaments (name, game_id, start_date, end_date, prize_pool, location) VALUES (%s,%s,%s,%s,%s,%s) RETURNING tournament_id",
            (
                fake.city() + " " + random.choice(["Open","Invitational","Championship","Masters","Cup"]),
                random.choice(game_ids),
                start.date(),
                end.date(),
                round(random.uniform(10000, 500000), 2),
                fake.city(),
            )
        )
        tournament_ids.append(cur.fetchone()[0])

    print("⚔️  Seeding matches (200)...")
    match_ids = []
    for _ in range(200):
        t1, t2 = random.sample(team_ids, 2)
        winner = random.choice([t1, t2])
        tournament_id = random.choice(tournament_ids)
        match_date = fake.date_time_between(start_date="-2y", end_date="now")
        cur.execute(
            "INSERT INTO matches (tournament_id, team1_id, team2_id, match_date, winner_team_id, stage) VALUES (%s,%s,%s,%s,%s,%s) RETURNING match_id",
            (tournament_id, t1, t2, match_date, winner, random.choice(STAGES))
        )
        match_ids.append(cur.fetchone()[0])

    print("📊 Seeding match_stats (2000)...")
    for _ in range(2000):
        cur.execute(
            "INSERT INTO match_stats (match_id, player_id, kills, deaths, assists, score) VALUES (%s,%s,%s,%s,%s,%s)",
            (
                random.choice(match_ids),
                random.choice(player_ids),
                random.randint(0, 40),
                random.randint(0, 30),
                random.randint(0, 25),
                round(random.uniform(0, 100), 2),
            )
        )

    print("📋 Seeding standings (120)...")
    seen = set()
    for _ in range(120):
        tid = random.choice(tournament_ids)
        tmid = random.choice(team_ids)
        if (tid, tmid) in seen:
            continue
        seen.add((tid, tmid))
        wins   = random.randint(0, 10)
        losses = random.randint(0, 10)
        cur.execute(
            "INSERT INTO standings (tournament_id, team_id, wins, losses, points, prize_won) VALUES (%s,%s,%s,%s,%s,%s)",
            (tid, tmid, wins, losses, wins * 3, round(random.uniform(0, 50000), 2))
        )

    print("💰 Seeding sponsors (40)...")
    for _ in range(40):
        cur.execute(
            "INSERT INTO sponsors (tournament_id, brand_name, sponsorship_amount) VALUES (%s,%s,%s)",
            (
                random.choice(tournament_ids),
                fake.company(),
                round(random.uniform(5000, 200000), 2),
            )
        )

    conn.commit()
    cur.close()
    conn.close()
    print("\n✅ Done! Database seeded successfully.")


if __name__ == "__main__":
    run_seed()
