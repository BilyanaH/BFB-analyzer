from unittest.mock import patch

from src.agent.tools.list_companies import list_companies

SFA = {"ticker": "SFA", "isin": "BG11SOSOBT18", "name": "Софарма АД", "aliases": ["sopharma", "софарма"]}


@patch("src.agent.tools.list_companies.Db.get_db")
def test_returns_companies_from_database(get_db):
    get_db.return_value.fetch_all.return_value = [SFA]

    assert list_companies() == [SFA]


@patch("src.agent.tools.list_companies.Db.get_db")
def test_returns_empty_list_when_no_companies(get_db):
    get_db.return_value.fetch_all.return_value = []

    assert list_companies() == []
