def format_coin(amount: float) -> str:
    """Formats numerical balances with thousands separator spaces for premium Uzbek UI."""
    return f"{amount:,.2f}".replace(",", " ")
