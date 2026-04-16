-- ============================================================
-- E-Sports Tournament Manager — PostgreSQL Schema
-- ============================================================

-- Drop tables if they exist (for clean re-runs)
DROP TABLE IF EXISTS sponsors CASCADE;
DROP TABLE IF EXISTS standings CASCADE;
DROP TABLE IF EXISTS match_stats CASCADE;
DROP TABLE IF EXISTS matches CASCADE;
DROP TABLE IF EXISTS tournaments CASCADE;
DROP TABLE IF EXISTS players CASCADE;
DROP TABLE IF EXISTS teams CASCADE;
DROP TABLE IF EXISTS games CASCADE;

-- 1. Games
CREATE TABLE games (
    game_id     SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    genre       VARCHAR(50),
    platform    VARCHAR(50),
    publisher   VARCHAR(100)
);

-- 2. Teams
CREATE TABLE teams (
    team_id       SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    country       VARCHAR(50),
    coach         VARCHAR(100),
    founded_year  INT,
    game_id       INT REFERENCES games(game_id) ON DELETE SET NULL
);

-- 3. Players
CREATE TABLE players (
    player_id    SERIAL PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    username     VARCHAR(50) UNIQUE NOT NULL,
    team_id      INT REFERENCES teams(team_id) ON DELETE SET NULL,
    role         VARCHAR(50),
    age          INT,
    nationality  VARCHAR(50)
);

-- 4. Tournaments
CREATE TABLE tournaments (
    tournament_id  SERIAL PRIMARY KEY,
    name           VARCHAR(100) NOT NULL,
    game_id        INT REFERENCES games(game_id) ON DELETE SET NULL,
    start_date     DATE,
    end_date       DATE,
    prize_pool     NUMERIC(12, 2),
    location       VARCHAR(100)
);

-- 5. Matches
CREATE TABLE matches (
    match_id       SERIAL PRIMARY KEY,
    tournament_id  INT REFERENCES tournaments(tournament_id) ON DELETE CASCADE,
    team1_id       INT REFERENCES teams(team_id) ON DELETE SET NULL,
    team2_id       INT REFERENCES teams(team_id) ON DELETE SET NULL,
    match_date     TIMESTAMP,
    winner_team_id INT REFERENCES teams(team_id) ON DELETE SET NULL,
    stage          VARCHAR(50)  -- e.g. Group Stage, Semi-Final, Final
);

-- 6. Match Stats (per player per match)
CREATE TABLE match_stats (
    stat_id    SERIAL PRIMARY KEY,
    match_id   INT REFERENCES matches(match_id) ON DELETE CASCADE,
    player_id  INT REFERENCES players(player_id) ON DELETE CASCADE,
    kills      INT DEFAULT 0,
    deaths     INT DEFAULT 0,
    assists    INT DEFAULT 0,
    score      NUMERIC(8, 2) DEFAULT 0
);

-- 7. Standings (per team per tournament)
CREATE TABLE standings (
    standing_id    SERIAL PRIMARY KEY,
    tournament_id  INT REFERENCES tournaments(tournament_id) ON DELETE CASCADE,
    team_id        INT REFERENCES teams(team_id) ON DELETE CASCADE,
    wins           INT DEFAULT 0,
    losses         INT DEFAULT 0,
    points         INT DEFAULT 0,
    prize_won      NUMERIC(12, 2) DEFAULT 0
);

-- 8. Sponsors
CREATE TABLE sponsors (
    sponsor_id           SERIAL PRIMARY KEY,
    tournament_id        INT REFERENCES tournaments(tournament_id) ON DELETE CASCADE,
    brand_name           VARCHAR(100) NOT NULL,
    sponsorship_amount   NUMERIC(12, 2)
);

-- ============================================================
-- Indexes for faster dashboard queries
-- ============================================================
CREATE INDEX idx_matches_tournament ON matches(tournament_id);
CREATE INDEX idx_match_stats_player ON match_stats(player_id);
CREATE INDEX idx_standings_tournament ON standings(tournament_id);
CREATE INDEX idx_players_team ON players(team_id);
