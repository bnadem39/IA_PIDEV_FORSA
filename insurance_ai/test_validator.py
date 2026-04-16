"""
Quick smoke-test for the validator module (no LM Studio required).
Run: python insurance_ai/test_validator.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from validator import validate_llm_output


def _assert(condition: bool, msg: str) -> None:
    if not condition:
        raise AssertionError(msg)


# ---- REJECT variants -------------------------------------------------
r = validate_llm_output("REJECT")
_assert(r.valid and r.is_reject, "Plain REJECT must be valid")

r = validate_llm_output("  REJECT  ")
_assert(r.valid and r.is_reject, "REJECT with whitespace must be valid")

r = validate_llm_output("reject")
_assert(r.valid and r.is_reject, "lowercase reject must be accepted and normalized")

# ---- Valid numeric ratings -------------------------------------------
for val_str, expected in [("0.5", 0.5), ("3.5", 3.5), ("1.5", 1.5), ("2", 2.0), ("2.25", 2.25)]:
    r = validate_llm_output(val_str)
    _assert(r.valid and not r.is_reject, f"'{val_str}' must be valid numeric")
    _assert(r.rating == expected, f"'{val_str}' expected {expected}, got {r.rating}")

# ---- Invalid outputs -------------------------------------------------
invalid_cases = [
    "0.4",          # below min
    "3.6",          # above max
    "1.5 ok",       # extra text
    "",             # empty
    "null",         # not a number
    '{"rating":1}', # JSON not allowed
    "The rating is 1.5",  # explanation not allowed
]
for bad in invalid_cases:
    r = validate_llm_output(bad)
    _assert(not r.valid, f"'{bad}' must be INVALID but was accepted")

print("All validator tests passed.")
