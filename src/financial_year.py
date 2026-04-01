from datetime import date


def get_financial_year(today=None):
    today = today or date.today()
    if today.month >= 4:
        start_year = today.year
    else:
        start_year = today.year - 1
    return f"{start_year}-{start_year + 1}"
