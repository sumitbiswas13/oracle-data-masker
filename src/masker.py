"""
Masking Engine
Provides masking strategies for different types of sensitive data.
"""

import re
import random
import string
import hashlib
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Any
from faker import Faker

fake = Faker()


class MaskStrategy(str, Enum):
    FAKE_NAME        = "fake_name"
    FAKE_EMAIL       = "fake_email"
    FAKE_PHONE       = "fake_phone"
    FAKE_ADDRESS     = "fake_address"
    FAKE_COMPANY     = "fake_company"
    FAKE_SSN         = "fake_ssn"
    FAKE_CREDIT_CARD = "fake_credit_card"
    FAKE_DATE        = "fake_date"
    FAKE_USERNAME    = "fake_username"
    REDACT           = "redact"           # Replace with ***
    HASH             = "hash"             # One-way SHA-256 hash (preserves uniqueness)
    PARTIAL          = "partial"          # Show first/last N chars, mask middle
    NULLIFY          = "nullify"          # Set to NULL
    RANDOM_NUMBER    = "random_number"    # Random number in same range
    RANDOM_STRING    = "random_string"    # Random string of same length


@dataclass
class ColumnMaskConfig:
    column_name: str
    strategy: MaskStrategy
    partial_visible_start: int = 2   # chars to show at start (for PARTIAL)
    partial_visible_end: int = 2     # chars to show at end (for PARTIAL)
    mask_char: str = "*"


def _mask_value(value: Any, config: ColumnMaskConfig) -> Any:
    if value is None:
        return None

    str_val = str(value)
    s = config.strategy

    if s == MaskStrategy.FAKE_NAME:
        return fake.name()
    elif s == MaskStrategy.FAKE_EMAIL:
        return fake.email()
    elif s == MaskStrategy.FAKE_PHONE:
        return fake.phone_number()
    elif s == MaskStrategy.FAKE_ADDRESS:
        return fake.address().replace("\n", ", ")
    elif s == MaskStrategy.FAKE_COMPANY:
        return fake.company()
    elif s == MaskStrategy.FAKE_SSN:
        return fake.ssn()
    elif s == MaskStrategy.FAKE_CREDIT_CARD:
        return fake.credit_card_number(card_type=None)
    elif s == MaskStrategy.FAKE_DATE:
        return str(fake.date_of_birth(minimum_age=18, maximum_age=80))
    elif s == MaskStrategy.FAKE_USERNAME:
        return fake.user_name()
    elif s == MaskStrategy.REDACT:
        return config.mask_char * max(len(str_val), 3)
    elif s == MaskStrategy.HASH:
        return hashlib.sha256(str_val.encode()).hexdigest()[:16]
    elif s == MaskStrategy.PARTIAL:
        n = len(str_val)
        start = config.partial_visible_start
        end = config.partial_visible_end
        if n <= start + end:
            return config.mask_char * n
        masked = str_val[:start] + config.mask_char * (n - start - end) + str_val[n - end:]
        return masked
    elif s == MaskStrategy.NULLIFY:
        return None
    elif s == MaskStrategy.RANDOM_NUMBER:
        try:
            num = int(value)
            magnitude = max(1, len(str(abs(num))))
            return random.randint(10 ** (magnitude - 1), 10 ** magnitude - 1)
        except (ValueError, TypeError):
            return value
    elif s == MaskStrategy.RANDOM_STRING:
        return "".join(random.choices(string.ascii_letters, k=len(str_val)))
    return value


def mask_row(row: dict, configs: list[ColumnMaskConfig]) -> dict:
    """Apply masking configs to a single row dict."""
    config_map = {c.column_name.upper(): c for c in configs}
    masked = {}
    for col, val in row.items():
        cfg = config_map.get(col.upper())
        masked[col] = _mask_value(val, cfg) if cfg else val
    return masked


def auto_detect_strategies(columns: list[str]) -> list[ColumnMaskConfig]:
    """
    Auto-detect likely sensitive columns by name and suggest a masking strategy.
    Returns a list of ColumnMaskConfig for columns that look sensitive.
    """
    patterns = [
        (r"(first|last|full|given|sur)?_?name$",          MaskStrategy.FAKE_NAME),
        (r"email",                                          MaskStrategy.FAKE_EMAIL),
        (r"phone|mobile|cell|fax",                         MaskStrategy.FAKE_PHONE),
        (r"address|street|city|state|zip|postcode|postal", MaskStrategy.FAKE_ADDRESS),
        (r"company|employer|organisation|organization",    MaskStrategy.FAKE_COMPANY),
        (r"ssn|social.?security|sin|tax.?id|nino",        MaskStrategy.FAKE_SSN),
        (r"credit.?card|card.?num|pan|cvv|cvc",           MaskStrategy.FAKE_CREDIT_CARD),
        (r"dob|date.?of.?birth|birth.?date",               MaskStrategy.FAKE_DATE),
        (r"username|user.?name|login|handle",              MaskStrategy.FAKE_USERNAME),
        (r"password|passwd|secret|token|api.?key",         MaskStrategy.HASH),
        (r"salary|wage|income|compensation",               MaskStrategy.RANDOM_NUMBER),
        (r"ip.?addr|ipv[46]",                              MaskStrategy.FAKE_PHONE),
    ]

    detected = []
    for col in columns:
        col_lower = col.lower()
        for pattern, strategy in patterns:
            if re.search(pattern, col_lower):
                detected.append(ColumnMaskConfig(column_name=col, strategy=strategy))
                break
    return detected
