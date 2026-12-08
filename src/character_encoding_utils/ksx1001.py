
_EUC_OFFSET = 0xA0


class KSX1001Exception(Exception):
    pass


class KSX1001EncodeError(KSX1001Exception):
    obj: str
    position: int
    reason: str

    def __init__(self, obj: str, position: int, reason: str) -> None:
        self.obj = obj
        self.position = position
        self.reason = reason

    def __str__(self) -> str:
        return f"'ksx1001' codec can't encode character '\\u{ord(self.obj):x}' in position {self.position}: {self.reason}"


class KSX1001DecodeError(KSX1001Exception):
    obj: bytes
    position: int
    reason: str

    def __init__(self, obj: bytes, position: int, reason: str) -> None:
        self.obj = obj
        self.position = position
        self.reason = reason

    def __str__(self) -> str:
        if len(self.obj) <= 1:
            return f"'ksx1001' codec can't decode byte 0x{self.obj[0]:x} in position {self.position}: {self.reason}"
        else:
            return f"'ksx1001' codec can't decode bytes in position {self.position}-{self.position + len(self.obj) - 1}: {self.reason}"


def encode(cs: str) -> bytes:
    bs = bytearray()
    for position, c in enumerate(cs):
        try:
            bs.extend(c.encode('euc_kr'))
        except UnicodeEncodeError as e:
            raise KSX1001EncodeError(c, position, e.reason) from e
    return bytes(bs)


def decode(bs: bytes | bytearray) -> str:
    cs = []
    cursor = 0
    passed = 0
    while True:
        if cursor >= len(bs):
            break
        bc = bytearray([bs[cursor]])
        cursor += 1

        if bc[0] > 0x7F:
            if cursor < len(bs):
                bc.append(bs[cursor])
                cursor += 1

        if bc == b'\xa4\xd4' and cursor + 5 < len(bs):
            if bs[cursor] == 0xA4 and bs[cursor + 2] == 0xA4 and bs[cursor + 4] == 0xA4:
                if 0xA1 <= bs[cursor + 1] <= 0xD4 and 0xA1 <= bs[cursor + 3] <= 0xD4 and 0xA1 <= bs[cursor + 5] <= 0xD4:
                    bc.append(bs[cursor])
                    bc.append(bs[cursor + 1])
                    bc.append(bs[cursor + 2])
                    bc.append(bs[cursor + 3])
                    bc.append(bs[cursor + 4])
                    bc.append(bs[cursor + 5])
                    cursor += 6

        if bc == b'\xa4\xd4':
            cs.append(chr(0x3164))  # Hangul Filler
        else:
            try:
                cs.append(bc.decode('euc_kr'))
            except UnicodeDecodeError as e:
                raise KSX1001DecodeError(bytes(bc), passed, e.reason) from e
        passed += len(bc)
    return ''.join(cs)


def query_coord(c: str) -> tuple[int, int]:
    if len(c) != 1:
        raise KSX1001Exception('must be one character')
    try:
        bs = encode(c)
    except KSX1001EncodeError as e:
        raise KSX1001Exception(f"'\\u{ord(c):x}' is not a 'ksx1001' character") from e
    if len(bs) == 1:
        raise KSX1001Exception(f"'\\u{ord(c):x}' is a ascii character")
    elif bs.startswith(b'\xa4\xd4') and len(bs) > 2:
        raise KSX1001Exception(f"'\\u{ord(c):x}' is not a 'ksx1001' character")
    row = bs[0] - _EUC_OFFSET
    col = bs[1] - _EUC_OFFSET
    return row, col


def query_chr(row: int, col: int) -> str:
    if row < 1 or row > 94 or col < 1 or col > 94:
        raise KSX1001Exception("'row' and 'col' must be between 1 and 94")
    try:
        return decode(bytes([row + _EUC_OFFSET, col + _EUC_OFFSET]))
    except KSX1001DecodeError as e:
        raise KSX1001Exception(f"'ksx1001' coord at ({row}, {col}) is undefined") from e


def get_categories() -> list[str]:
    return ['other', 'syllable', 'hanja']


def query_category(c: str) -> str | None:
    if len(c) != 1:
        raise ValueError('must be one character')
    try:
        row = query_coord(c)[0]
    except KSX1001Exception:
        return None
    if 1 <= row <= 12:
        return 'other'
    elif 16 <= row <= 40:
        return 'syllable'
    elif 42 <= row <= 93:
        return 'hanja'
    else:
        return None


def _build_alphabet_by_rows_between(row_start: int, row_end: int) -> list[str]:
    alphabet = []
    for row in range(row_start, row_end + 1):
        for col in range(1, 94 + 1):
            try:
                c = query_chr(row, col)
                alphabet.append(c)
            except KSX1001Exception:
                pass
    return alphabet


_ALPHABET_OTHER = _build_alphabet_by_rows_between(1, 12)
_ALPHABET_SYLLABLE = _build_alphabet_by_rows_between(16, 40)
_ALPHABET_HANJA = _build_alphabet_by_rows_between(42, 93)
_ALPHABET = _ALPHABET_OTHER + _ALPHABET_SYLLABLE + _ALPHABET_HANJA


def get_alphabet_other() -> list[str]:
    return _ALPHABET_OTHER.copy()


def get_alphabet_syllable() -> list[str]:
    return _ALPHABET_SYLLABLE.copy()


def get_alphabet_hanja() -> list[str]:
    return _ALPHABET_HANJA.copy()


def get_alphabet() -> list[str]:
    return _ALPHABET.copy()


def get_other_count() -> int:
    return len(_ALPHABET_OTHER)


def get_syllable_count() -> int:
    return len(_ALPHABET_SYLLABLE)


def get_hanja_count() -> int:
    return len(_ALPHABET_HANJA)


def get_count() -> int:
    return len(_ALPHABET)
