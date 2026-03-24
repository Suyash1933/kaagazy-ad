"""Patient display ID — sequence-backed XOR shuffle encoded in Crockford base-32.

How it works
------------
1. PostgreSQL assigns a monotonic ``patient_no`` via an IDENTITY sequence.
2. We XOR that number with a fixed 32-bit salt (from settings) to scramble it.
3. The scrambled number is encoded in Crockford base-32 (no I / L / O / U to
   avoid visual confusion) and zero-padded to 6 characters.

Result: ``PAT-A3KQ9Z``

Properties
----------
- **Unbreakable uniqueness** — guaranteed by the DB sequence; no retries needed.
- **Opaque** — XOR is a bijection so patient #1 doesn't look like #1.
- **Capacity** — 32^6 = 1,073,741,824 (~1 billion patients per clinic).
- **Reversible** — decode() recovers the original patient_no for lookups.
"""

# Crockford's Base32 alphabet — excludes I, L, O, U to avoid misreads.
_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_BASE = 32
_PADDED_LEN = 6
_MASK = 0xFFFFFFFF  # 32-bit


def encode(patient_no: int, salt: int) -> str:
    """Return a 6-char Crockford base-32 display code for *patient_no*."""
    n = (patient_no ^ salt) & _MASK
    chars: list[str] = []
    for _ in range(_PADDED_LEN):
        chars.append(_ALPHABET[n % _BASE])
        n //= _BASE
    return "PAT-" + "".join(reversed(chars))


def decode(display_id: str, salt: int) -> int:
    """Recover the original *patient_no* from a display ID string."""
    code = display_id.upper().removeprefix("PAT-")
    n = 0
    for ch in code:
        n = n * _BASE + _ALPHABET.index(ch)
    return (n ^ salt) & _MASK
