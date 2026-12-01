"""Check digits for the two identifiers in the holdings: LEI (ISO 17442) and ISIN (ISO 6166)."""
import re

LEI = re.compile(r"^[A-Z0-9]{18}[0-9]{2}$")
ISIN = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")


def _letters_to_digits(s):
    return "".join(str(int(c, 36)) for c in s)


def lei_ok(lei):
    """ISO 17442 uses ISO 7064 MOD 97-10: letters become 10..35 and the whole number mod 97 must equal 1."""
    if not isinstance(lei, str) or not LEI.match(lei):
        return 0
    return 1 if int(_letters_to_digits(lei)) % 97 == 1 else 0


def isin_ok(isin):
    """ISIN: letters become 10..35, then the Luhn check over the digit string must pass."""
    if not isinstance(isin, str) or not ISIN.match(isin):
        return 0
    digits = _letters_to_digits(isin[:-1])
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            d = d - 9 if d > 9 else d
        total += d
    return 1 if (10 - total % 10) % 10 == int(isin[-1]) else 0
