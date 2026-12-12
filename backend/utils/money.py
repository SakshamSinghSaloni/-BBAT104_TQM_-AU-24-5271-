"""
Currency formatting helpers with ISO 4217 integer minor-unit precision and Indian (en-IN) grouping.
"""

from __future__ import annotations

_CURRENCY_SYMBOLS: dict[str, str] = {
    "INR": "\u20b9",
    "USD": "$",
}


def format_indian_number(amount: int) -> str:
    """Format an integer using the Indian numbering system (e.g. 1999 -> '1,999', 100000 -> '1,00,000')."""
    if amount < 0:
        return f"-{format_indian_number(-amount)}"
    digits = str(int(amount))
    if len(digits) <= 3:
        return digits
    last_three = digits[-3:]
    prefix = digits[:-3]
    groups: list[str] = []
    while len(prefix) > 2:
        groups.append(prefix[-2:])
        prefix = prefix[:-2]
    if prefix:
        groups.append(prefix)
    return ",".join(reversed(groups)) + "," + last_three


def format_currency(minor_units: int, currency: str = "INR") -> str:
    """Convert integer minor units (paise/cents) to a localized price string (e.g. '₹1,999')."""
    code = (currency or "INR").strip().upper()
    sign = "-" if minor_units < 0 else ""
    abs_minor = abs(int(minor_units))
    major, rem = divmod(abs_minor, 100)

    if code == "INR":
        formatted_major = format_indian_number(major)
        symbol = _CURRENCY_SYMBOLS["INR"]
        return f"{sign}{symbol}{formatted_major}" if rem == 0 else f"{sign}{symbol}{formatted_major}.{rem:02d}"

    formatted_major = f"{major:,}"
    if code in _CURRENCY_SYMBOLS:
        symbol = _CURRENCY_SYMBOLS[code]
        return f"{sign}{symbol}{formatted_major}" if rem == 0 else f"{sign}{symbol}{formatted_major}.{rem:02d}"

    return f"{sign}{code} {formatted_major}" if rem == 0 else f"{sign}{code} {formatted_major}.{rem:02d}"
