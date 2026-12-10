"""Tests on the rebuilt database. Run `python run_pipeline.py` first, then `python -m pytest -q tests`."""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import DB  # noqa: E402


@pytest.fixture(scope="module")
def con():
    c = sqlite3.connect(DB)
    yield c
    c.close()


def one(con, q):
    return con.execute(q).fetchone()[0]


def test_one_line_per_client(con):
    assert one(con, "SELECT COUNT(email) - COUNT(DISTINCT email) FROM clients_clean") == 0
    assert one(con, "SELECT COUNT(phone) - COUNT(DISTINCT phone) FROM clients_clean") == 0


def test_lines_are_all_accounted_for(con):
    raw = one(con, "SELECT COUNT(*) FROM raw_clients")
    assert one(con, "SELECT SUM(lines) FROM row_counts WHERE step_no BETWEEN 2 AND 5") == raw


def test_clean_base_passes_every_control(con):
    assert one(con, "SELECT SUM(clean_lines) FROM quality_checks") == 0
    assert one(con, "SELECT COUNT(*) FROM quality_checks WHERE raw_lines = 0") == 0


def test_phone_format(con):
    assert one(con, "SELECT COUNT(*) FROM clients_clean WHERE phone IS NOT NULL "
                    "AND (LENGTH(phone) <> 12 OR phone NOT LIKE '+324%')") == 0


@pytest.mark.parametrize("typed, expected", [
    ("0499 55 01 23", "+32499550123"), ("0499/55.01.23", "+32499550123"), ("+32499550123", "+32499550123"),
    ("0032 499 55 01 23", "+32499550123"), ("+32 (0)499 55 01 23", "+32499550123"), ("499550123", "+32499550123"),
])
def test_phone_rule(con, typed, expected):
    con.execute("INSERT INTO raw_clients (client_id, first_name, last_name, phone) VALUES ('T-1', 'A', 'B', ?)", (typed,))
    try:
        assert one(con, "SELECT phone FROM stg_clients WHERE client_id = 'T-1'") == expected
    finally:
        con.rollback()


@pytest.mark.parametrize("typed, expected", [
    ("2024-03-12", "2024-03-12"), ("12/03/2024", "2024-03-12"), ("12-03-2024", "2024-03-12"),
    ("2024/03/12", "2024-03-12"), ("12/03/2031", None),
])
def test_date_rule(con, typed, expected):
    con.execute("INSERT INTO raw_clients (client_id, first_name, last_name, signup_date) VALUES ('T-2', 'A', 'B', ?)", (typed,))
    try:
        assert one(con, "SELECT signup_date FROM stg_clients WHERE client_id = 'T-2'") == expected
    finally:
        con.rollback()


def test_refusals_are_never_in_the_mailing_list(con):
    assert one(con, "SELECT COUNT(*) FROM v_mailing_list m JOIN clients_clean c USING (client_id) "
                    "WHERE c.consent <> 'Yes'") == 0


def test_segments_cover_the_base(con):
    assert one(con, "SELECT SUM(clients) FROM v_segment_summary") == one(con, "SELECT COUNT(*) FROM clients_clean")
