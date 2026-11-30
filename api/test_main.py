"""API tests: real HTTP requests against a tiny database built from sql/schema.sql.

Run from the repo root:  .venv/Scripts/python -m pytest api
"""
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main

SCHEMA = (Path(__file__).resolve().parent.parent / 'sql' / 'schema.sql').read_text()

TEAMS = [  # team_id, espn_name, torvik_name, is_acc
    (258, 'Virginia', 'Virginia', 1),
    (150, 'Duke', 'Duke', 1),
    (47, 'Howard', 'Howard', 0),
    (9001, 'Bridgewater', None, 0),  # non-Division I, no rating
    (221, 'Pittsburgh', 'Pittsburgh', 1),
    (228, 'Clemson', 'Clemson', 1),
    (2329, 'Lehigh', 'Lehigh', 0),  # long-decimal ratings, no games
]
GAMES = [  # game_id, game_date (Eastern), start_utc, home_id, away_id, home_score, away_score, neutral, conference_game
    (1, '2026-11-14', '2026-11-15T00:00Z', 258, 47, 80, 61, 0, 0),
    (2, '2026-11-14', '2026-11-14T21:00Z', 150, 9001, 95, 50, 0, 0),
    (3, '2026-11-20', '2026-11-21T00:30Z', 150, 258, 70, 72, 1, 1),
] + [  # six Duke home games against Howard, two on Nov 25, so last_five has to cut and order
    (10 + i, day, utc, 150, 47, 60 + i, 50, 0, 0) for i, (day, utc) in enumerate([
        ('2026-11-21', '2026-11-22T00:00Z'), ('2026-11-22', '2026-11-23T00:00Z'), ('2026-11-23', '2026-11-24T00:00Z'),
        ('2026-11-24', '2026-11-25T00:00Z'), ('2026-11-25', '2026-11-25T17:00Z'), ('2026-11-25', '2026-11-26T00:00Z')])
] + [  # Pittsburgh 1-0 and Clemson 3-1, all against Howard: the two soft schedules
    (20, '2026-11-05', '2026-11-06T00:00Z', 221, 47, 70, 60, 0, 0),
    (21, '2026-11-06', '2026-11-07T00:00Z', 228, 47, 70, 60, 0, 0),
    (22, '2026-11-07', '2026-11-08T00:00Z', 228, 47, 70, 60, 0, 0),
    (23, '2026-11-08', '2026-11-09T00:00Z', 228, 47, 70, 60, 0, 0),
    (24, '2026-11-09', '2026-11-10T00:00Z', 47, 228, 70, 60, 0, 0),
]
TEAM_GAMES = [  # game_id, team_id, opponent_id, site, pts_for, pts_against, margin, won
    (1, 258, 47, 'home', 80, 61, 19, 1), (1, 47, 258, 'away', 61, 80, -19, 0),
    (2, 150, 9001, 'home', 95, 50, 45, 1), (2, 9001, 150, 'away', 50, 95, -45, 0),
    (3, 150, 258, 'neutral', 70, 72, -2, 0), (3, 258, 150, 'neutral', 72, 70, 2, 1),
] + [row for i in range(6) for row in ((10 + i, 150, 47, 'home', 60 + i, 50, 10 + i, 1),
                                        (10 + i, 47, 150, 'away', 50, 60 + i, -10 - i, 0))] + [
    (20, 221, 47, 'home', 70, 60, 10, 1), (20, 47, 221, 'away', 60, 70, -10, 0),
    (21, 228, 47, 'home', 70, 60, 10, 1), (21, 47, 228, 'away', 60, 70, -10, 0),
    (22, 228, 47, 'home', 70, 60, 10, 1), (22, 47, 228, 'away', 60, 70, -10, 0),
    (23, 228, 47, 'home', 70, 60, 10, 1), (23, 47, 228, 'away', 60, 70, -10, 0),
    (24, 47, 228, 'home', 70, 60, 10, 1), (24, 228, 47, 'away', 60, 70, -10, 0),
]
PLAYER_GAMES = [(*row, 0, 0, 0) for row in [  # game_id, player_id, team_id, player_name, pts, reb (ast, stl, blk = 0)
    # 11 Duke players, 3 games each: player 100+k averages k points and 10-k rebounds
    *[(g, 100 + k, 150, f'Player {100 + k}', k, 10 - k) for k in range(11) for g in (10, 11, 12)],
    # left out of /leaders despite scoring more: only 2 games, and a non-ACC player
    (1, 200, 258, 'Two Games', 30, 30), (3, 200, 258, 'Two Games', 30, 30),
    *[(g, 300, 47, 'Howard Star', 40, 40) for g in (10, 11, 12)],
]] + [
    # game_id, player_id, team_id, player_name, pts, reb, ast, stl, blk
    *[(g, 400, 150, 'All Around', 0, 0, 21, 22, 23) for g in (10, 11, 12)],  # leads only assists, steals, blocks
    (10, 500, 150, 'Spotty', 0, 0, 0, 0, 30),  # blocks recorded in 1 of 3 games: too few for blocks
    (11, 500, 150, 'Spotty', 0, 0, 0, 0, None), (12, 500, 150, 'Spotty', 0, 0, 0, 0, None),
]
RATINGS = [  # torvik_name, snapshot_date, adjoe, adjde, barthag  (Duke favored on Nov 10, Virginia on Nov 28)
    ('Virginia', '2026-11-10', 120.0, 95.0, 0.93), ('Duke', '2026-11-10', 121.0, 92.0, 0.96),
    ('Howard', '2026-11-10', 98.0, 110.0, 0.21),
    ('Virginia', '2026-11-28', 124.0, 96.0, 0.95), ('Duke', '2026-11-28', 121.0, 94.0, 0.94),
    ('Howard', '2026-11-28', 97.3, 111.1, 0.18),  # decimals: 97.3 - 111.1 is -13.799999999999997 in floats
    ('Pittsburgh', '2026-11-28', 110.0, 100.0, 0.75), ('Clemson', '2026-11-28', 112.0, 99.0, 0.80),
    ('Lehigh', '2026-11-28', 101.23456, 99.87654, 0.5123456),
]


@pytest.fixture
def client(tmp_path, monkeypatch):
    db = tmp_path / 'acc.db'
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    con.executemany('INSERT INTO teams VALUES (?, ?, ?, ?)', TEAMS)
    con.executemany('INSERT INTO games VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', GAMES)
    con.executemany('INSERT INTO team_games (game_id, team_id, opponent_id, site, pts_for, pts_against, margin, won) '
                    'VALUES (?, ?, ?, ?, ?, ?, ?, ?)', TEAM_GAMES)
    con.executemany('INSERT INTO player_games (game_id, player_id, team_id, player_name, pts, reb, ast, stl, blk) '
                    'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', PLAYER_GAMES)
    con.executemany('INSERT INTO ratings (torvik_name, snapshot_date, adjoe, adjde, barthag) VALUES (?, ?, ?, ?, ?)',
                    RATINGS)
    con.commit()
    con.close()
    monkeypatch.setattr(main, 'DB_PATH', db)
    return TestClient(main.app)


def test_games_on_a_date_lists_both_teams_and_scores(client):
    r = client.get('/games', params={'date': '2026-11-14'})
    assert r.status_code == 200
    assert r.json() == [  # ordered by start time: Duke tipped off before Virginia
        {'game_id': 2, 'game_date': '2026-11-14', 'home_team': 'Duke', 'home_score': 95,
         'away_team': 'Bridgewater', 'away_score': 50, 'neutral': False},
        {'game_id': 1, 'game_date': '2026-11-14', 'home_team': 'Virginia', 'home_score': 80,
         'away_team': 'Howard', 'away_score': 61, 'neutral': False},
    ]


def test_games_on_a_day_with_no_games_is_an_empty_list(client):
    r = client.get('/games', params={'date': '2026-11-15'})
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.parametrize('bad', ['2026-13-40', '2026-02-30', 'nov5', '20261114', '2026-1-5', ''])
def test_games_with_a_malformed_date_is_400(client, bad):
    r = client.get('/games', params={'date': bad})
    assert r.status_code == 400
    assert 'YYYY-MM-DD' in r.json()['detail']


def test_games_at_a_neutral_site_says_so(client):
    r = client.get('/games', params={'date': '2026-11-20'})
    assert r.json() == [{'game_id': 3, 'game_date': '2026-11-20', 'home_team': 'Duke', 'home_score': 70,
                         'away_team': 'Virginia', 'away_score': 72, 'neutral': True}]


def test_missing_database_is_a_readable_503(client, monkeypatch, tmp_path):
    monkeypatch.setattr(main, 'DB_PATH', tmp_path / 'not_uploaded.db')
    r = client.get('/games', params={'date': '2026-11-14'})
    assert r.status_code == 503
    assert r.json() == {'detail': 'database unavailable'}


def test_team_by_name_in_any_case_has_summary_and_last_games(client):
    r = client.get('/teams/vIrGiNiA')
    assert r.status_code == 200
    assert r.json() == {
        'team': 'Virginia', 'team_id': 258, 'is_acc': True, 'wins': 2, 'losses': 0,
        'snapshot_date': '2026-11-28', 'adj_em': 28.0, 'barthag': 0.95,
        'last_five': [  # newest first
            {'game_date': '2026-11-20', 'opponent': 'Duke', 'site': 'neutral', 'pts_for': 72, 'pts_against': 70, 'margin': 2},
            {'game_date': '2026-11-14', 'opponent': 'Howard', 'site': 'home', 'pts_for': 80, 'pts_against': 61, 'margin': 19},
        ],
    }


def test_team_by_espn_id(client):
    assert client.get('/teams/258').json()['team'] == 'Virginia'


def test_unknown_team_is_404(client):
    r = client.get('/teams/Gonzaga')
    assert r.status_code == 404
    assert r.json() == {'detail': 'unknown team: Gonzaga'}


@pytest.mark.parametrize('attack', ["Virginia' OR '1'='1", "x'; DROP TABLE teams; --"])
def test_sql_in_a_team_name_is_404_and_changes_nothing(client, attack):
    assert client.get(f'/teams/{attack}').status_code == 404
    assert client.get('/teams/Duke').status_code == 200  # teams table still there
    assert len(client.get('/games', params={'date': '2026-11-14'}).json()) == 2


def test_unrated_team_has_record_but_no_rating(client):
    body = client.get('/teams/bridgewater').json()
    assert (body['wins'], body['losses'], body['adj_em'], body['barthag']) == (0, 1, None, None)


def test_matchup_uses_the_newest_ratings(client):
    r = client.get('/matchup', params={'a': 'duke', 'b': 'Virginia'})  # favorite is b
    assert r.status_code == 200
    assert r.json() == {
        'snapshot_date': '2026-11-28',
        'a': {'team': 'Duke', 'adjoe': 121.0, 'adjde': 94.0, 'adj_em': 27.0, 'barthag': 0.94},
        'b': {'team': 'Virginia', 'adjoe': 124.0, 'adjde': 96.0, 'adj_em': 28.0, 'barthag': 0.95},
        'favorite': 'Virginia',  # on Nov 10 it would have been Duke
        'adj_em_gap': 1.0,
    }


@pytest.mark.parametrize('a, b, detail', [
    ('Gonzaga', 'Duke', 'unknown team: Gonzaga'),
    ('Duke', 'Bridgewater', 'no Torvik rating for Bridgewater'),
])
def test_matchup_with_an_unknown_or_unrated_team_is_404(client, a, b, detail):
    r = client.get('/matchup', params={'a': a, 'b': b})
    assert r.status_code == 404
    assert r.json() == {'detail': detail}


def test_matchup_with_equal_barthag_has_no_favorite(client):
    body = client.get('/matchup', params={'a': 'Duke', 'b': '150'}).json()
    assert (body['favorite'], body['adj_em_gap']) == (None, 0.0)


def test_matchup_favorite_can_be_a_and_numbers_are_rounded(client):
    body = client.get('/matchup', params={'a': 'Virginia', 'b': 'Howard'}).json()
    assert (body['favorite'], body['b']['adj_em'], body['adj_em_gap']) == ('Virginia', -13.8, 41.8)


def test_team_rating_is_rounded(client):
    assert client.get('/teams/howard').json()['adj_em'] == -13.8


def test_last_five_is_the_five_newest_games_latest_tipoff_first(client):
    games = client.get('/teams/duke').json()['last_five']
    assert [(g['game_date'], g['pts_for']) for g in games] == [
        ('2026-11-25', 65), ('2026-11-25', 64), ('2026-11-24', 63), ('2026-11-23', 62), ('2026-11-22', 61)]


def test_teams_lists_every_acc_team_with_record_rating_schedule_and_label(client):
    # average opponent barthag (newest snapshot, unrated opponents left out):
    #   Virginia (Howard .18, Duke .94) = .56 -> top third;  Duke (Virginia .95, Howard .18 x6) = .29 -> middle
    #   Pittsburgh and Clemson (Howard only) = .18 -> bottom third
    r = client.get('/teams')
    assert r.status_code == 200
    assert r.json() == [
        {'team': 'Clemson', 'team_id': 228, 'wins': 3, 'losses': 1, 'win_pct': 0.75, 'adj_em': 13.0,
         'avg_opp_barthag': 0.18, 'label': 'record flatters'},
        {'team': 'Duke', 'team_id': 150, 'wins': 7, 'losses': 1, 'win_pct': 0.875, 'adj_em': 27.0,
         'avg_opp_barthag': 0.29, 'label': 'battle-tested'},
        {'team': 'Pittsburgh', 'team_id': 221, 'wins': 1, 'losses': 0, 'win_pct': 1.0, 'adj_em': 10.0,
         'avg_opp_barthag': 0.18, 'label': 'unbeaten, soft schedule'},
        {'team': 'Virginia', 'team_id': 258, 'wins': 2, 'losses': 0, 'win_pct': 1.0, 'adj_em': 28.0,
         'avg_opp_barthag': 0.56, 'label': 'proven'},
    ]


def test_leaders_are_the_top_ten_acc_players_per_game_with_three_or_more_games(client):
    r = client.get('/leaders', params={'stat': 'points'})
    assert r.status_code == 200
    body = r.json()
    assert body[0] == {'player': 'Player 110', 'team': 'Duke', 'games': 3, 'per_game': 10.0}
    assert [(p['player'], p['per_game']) for p in body] == [(f'Player {100 + k}', float(k)) for k in range(10, 0, -1)]


def test_leaders_for_another_stat_use_that_column(client):
    assert client.get('/leaders', params={'stat': 'rebounds'}).json()[0]['player'] == 'Player 100'


@pytest.mark.parametrize('bad', ['dunks', 'pts', '', 'points; DROP TABLE player_games'])
def test_leaders_for_an_unknown_stat_is_400(client, bad):
    r = client.get('/leaders', params={'stat': bad})
    assert r.status_code == 400
    assert r.json() == {'detail': 'stat must be one of: points, rebounds, assists, steals, blocks'}


@pytest.mark.parametrize('stat, per_game', [('assists', 21.0), ('steals', 22.0), ('blocks', 23.0)])
def test_each_stat_reads_its_own_column(client, stat, per_game):
    top = client.get('/leaders', params={'stat': stat}).json()[0]
    assert (top['player'], top['per_game'], top['games']) == ('All Around', per_game, 3)


def test_a_player_counts_only_games_where_the_stat_was_recorded(client):
    assert 'Spotty' not in [p['player'] for p in client.get('/leaders', params={'stat': 'blocks'}).json()]


def test_ratings_are_rounded_for_display(client):
    assert client.get('/teams/lehigh').json()['barthag'] == 0.512
    a = client.get('/matchup', params={'a': 'Lehigh', 'b': 'Howard'}).json()['a']
    assert a == {'team': 'Lehigh', 'adjoe': 101.23, 'adjde': 99.88, 'adj_em': 1.36, 'barthag': 0.512}


def test_favorite_uses_unrounded_barthag(client, tmp_path):
    # 0.9001 and 0.9004 both round to 0.900, but Virginia is still the favorite
    con = sqlite3.connect(main.DB_PATH)
    con.execute("UPDATE ratings SET barthag = 0.9004 WHERE torvik_name = 'Virginia' AND snapshot_date = '2026-11-28'")
    con.execute("UPDATE ratings SET barthag = 0.9001 WHERE torvik_name = 'Duke' AND snapshot_date = '2026-11-28'")
    con.commit()
    con.close()
    body = client.get('/matchup', params={'a': 'Duke', 'b': 'Virginia'}).json()
    assert (body['a']['barthag'], body['b']['barthag'], body['favorite']) == (0.9, 0.9, 'Virginia')
