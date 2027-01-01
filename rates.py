import json
import re
import sys
from datetime import date
from decimal import Decimal, localcontext

import requests


def _validate_rate(rate):
    if type(rate) not in (int, float) or not 0 < rate <= sys.float_info.max:
        raise ValueError("Invalid exchange rate")


def parse_rate(raw: bytes, base: str, quote: str) -> dict:
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except RecursionError as error:
        raise ValueError("Rate response nested too deeply") from error
    if not isinstance(data, dict):
        raise ValueError("Invalid rate response")
    if data.get("base", base) != base or data.get("quote", quote) != quote:
        raise ValueError("Unexpected currency pair")

    day = data.get("date")
    if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
        raise ValueError("Invalid rate date")
    _validate_rate(data.get("rate"))
    return data


def fetch_rate(base: str, quote: str) -> dict:
    codes = []
    for code in (base, quote):
        if not isinstance(code, str) or not re.fullmatch("[a-zA-Z]{3}", code.strip()):
            raise ValueError("Invalid currency code")
        codes.append(code.strip().upper())
    base, quote = codes
    response = requests.get(
        f"https://api.frankfurter.dev/v2/rate/{base}/{quote}", timeout=10
    )
    response.raise_for_status()
    return parse_rate(response.content, base, quote)


def validate_amount(amount: float) -> None:
    if type(amount) not in (int, float) or not 0 <= amount <= sys.float_info.max:
        raise ValueError("Invalid conversion amount")


def convert_amount(amount: float, rate: float) -> float:
    _validate_rate(rate)
    validate_amount(amount)
    # Multiply the decimal values people see: binary floats turn 3 * 0.1
    # into 0.30000000000000004.
    with localcontext() as context:
        context.prec = 700  # exact for any two accepted operands
        total = float(Decimal(repr(amount)) * Decimal(repr(rate)))
    if total > sys.float_info.max or (amount > 0 and total == 0):
        raise ValueError("Invalid conversion amount")
    return total


def format_number(value) -> str:
    """Thousands separators that never fall back to exponent notation."""
    if type(value) not in (int, float) or not abs(value) <= sys.float_info.max:
        raise ValueError("Invalid number")
    if value == 0:
        value = abs(value)  # a typed "-0" must not display as -0.0
    return format(Decimal(repr(value)), ",f")
