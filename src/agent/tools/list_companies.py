from src.database.db import Db

LIST_COMPANIES_SQL = """
    SELECT companies.ticker, companies.isin, companies.name,
           COALESCE(
               array_agg(company_aliases.alias ORDER BY company_aliases.alias)
                   FILTER (WHERE company_aliases.alias IS NOT NULL),
               '{}'
           ) AS aliases
    FROM companies
    LEFT JOIN company_aliases ON company_aliases.ticker = companies.ticker
    GROUP BY companies.ticker, companies.isin, companies.name
    ORDER BY companies.ticker
"""

LIST_COMPANIES_TOOL = {
    "name": "list_companies",
    "description": (
        "List all Bulgarian Stock Exchange companies this assistant covers. "
        "Returns one object per company with these fields:\n"
        "- ticker: stock exchange code, e.g. SFA; use it for other tools\n"
        "- isin: 12-character international security code, e.g. BG11SOSOBT18\n"
        "- name: official company name, e.g. Софарма АД\n"
        "- aliases: other names users may write, e.g. [\"sopharma\", \"софарма\"]; can be empty\n"
        "Call this before using any ticker, to map the company name the user wrote to its ticker. "
        "If the company is not in the list, tell the user it isn't covered."
    ),
    "input_schema": {"type": "object", "properties": {}},
}


def list_companies() -> list[dict]:
    """Return every covered company with its ticker, ISIN, name and aliases."""
    return Db.get_db().fetch_all(LIST_COMPANIES_SQL)
