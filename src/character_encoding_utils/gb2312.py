
_EUC_OFFSET = 0xA0


class GB2312Exception(Exception):
    pass


class GB2312EncodeError(GB2312Exception):
    obj: str
    position: int
    reason: str

    def __init__(self, obj: str, position: int, reason: str) -> None:
        self.obj = obj
        self.position = position
        self.reason = reason

    def __str__(self) -> str:
        return f"'gb2312' codec can't encode character '\\u{ord(self.obj):x}' in position {self.position}: {self.reason}"


class GB2312DecodeError(GB2312Exception):
    obj: bytes
    position: int
    reason: str

    def __init__(self, obj: bytes, position: int, reason: str) -> None:
        self.obj = obj
        self.position = position
        self.reason = reason

    def __str__(self) -> str:
        if len(self.obj) <= 1:
            return f"'gb2312' codec can't decode byte 0x{self.obj[0]:x} in position {self.position}: {self.reason}"
        else:
            return f"'gb2312' codec can't decode bytes in position {self.position}-{self.position + len(self.obj) - 1}: {self.reason}"


def encode(cs: str) -> bytes:
    bs = bytearray()
    for position, c in enumerate(cs):
        try:
            bs.extend(c.encode('gb2312'))
        except UnicodeEncodeError as e:
            raise GB2312EncodeError(c, position, e.reason) from e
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

        try:
            cs.append(bc.decode('gb2312'))
        except UnicodeDecodeError as e:
            raise GB2312DecodeError(bytes(bc), passed, e.reason) from e
        passed += len(bc)
    return ''.join(cs)


def query_coord(c: str) -> tuple[int, int]:
    if len(c) != 1:
        raise GB2312Exception('must be one character')
    try:
        bs = encode(c)
    except GB2312EncodeError as e:
        raise GB2312Exception(f"'\\u{ord(c):x}' is not a 'gb2312' character") from e
    if len(bs) == 1:
        raise GB2312Exception(f"'\\u{ord(c):x}' is a ascii character")
    row = bs[0] - _EUC_OFFSET
    col = bs[1] - _EUC_OFFSET
    return row, col


def query_chr(row: int, col: int) -> str:
    if row < 1 or row > 94 or col < 1 or col > 94:
        raise GB2312Exception("'row' and 'col' must be between 1 and 94")
    try:
        return decode(bytes([row + _EUC_OFFSET, col + _EUC_OFFSET]))
    except GB2312DecodeError as e:
        raise GB2312Exception(f"'gb2312' coord at ({row}, {col}) is undefined") from e


def get_categories() -> list[str]:
    return ['other', 'level-1', 'level-2']


def query_category(c: str) -> str | None:
    if len(c) != 1:
        raise ValueError('must be one character')
    try:
        row = query_coord(c)[0]
    except GB2312Exception:
        return None
    if 1 <= row <= 9:
        return 'other'
    elif 16 <= row <= 55:
        return 'level-1'
    elif 56 <= row <= 87:
        return 'level-2'
    else:
        return None


def _build_alphabet_by_rows_between(row_start: int, row_end: int) -> list[str]:
    alphabet = []
    for row in range(row_start, row_end + 1):
        for col in range(1, 94 + 1):
            try:
                c = query_chr(row, col)
                alphabet.append(c)
            except GB2312Exception:
                pass
    return alphabet


_ALPHABET_OTHER = _build_alphabet_by_rows_between(1, 9)
_ALPHABET_LEVEL_1 = _build_alphabet_by_rows_between(16, 55)
_ALPHABET_LEVEL_2 = _build_alphabet_by_rows_between(56, 87)
_ALPHABET = _ALPHABET_OTHER + _ALPHABET_LEVEL_1 + _ALPHABET_LEVEL_2


def get_alphabet_other() -> list[str]:
    return _ALPHABET_OTHER.copy()


def get_alphabet_level_1() -> list[str]:
    return _ALPHABET_LEVEL_1.copy()


def get_alphabet_level_2() -> list[str]:
    return _ALPHABET_LEVEL_2.copy()


def get_alphabet() -> list[str]:
    return _ALPHABET.copy()


def get_other_count() -> int:
    return len(_ALPHABET_OTHER)


def get_level_1_count() -> int:
    return len(_ALPHABET_LEVEL_1)


def get_level_2_count() -> int:
    return len(_ALPHABET_LEVEL_2)


def get_count() -> int:
    return len(_ALPHABET)
