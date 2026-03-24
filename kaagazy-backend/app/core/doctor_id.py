"""Doctor display ID — global sequence-backed XOR shuffle encoded in Crockford base-32.

Same algorithm as patient_id.py but with a "DOC-" prefix and a separate salt,
so doctor and patient IDs never collide even if their sequence numbers match.

Result: ``DOC-X7MQ4R``
"""

_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_BASE = 32
_PADDED_LEN = 6
_MASK = 0xFFFFFFFF  # 32-bit


def encode(user_no: int, salt: int) -> str:
    """Return a 6-char Crockford base-32 display code for *user_no*."""
    n = (user_no ^ salt) & _MASK
    chars: list[str] = []
    for _ in range(_PADDED_LEN):
        chars.append(_ALPHABET[n % _BASE])
        n //= _BASE
    return "DOC-" + "".join(reversed(chars))


def decode(display_id: str, salt: int) -> int:
    """Recover the original *user_no* from a display ID string."""
    code = display_id.upper().removeprefix("DOC-")
    n = 0
    for ch in code:
        n = n * _BASE + _ALPHABET.index(ch)
    return (n ^ salt) & _MASK
