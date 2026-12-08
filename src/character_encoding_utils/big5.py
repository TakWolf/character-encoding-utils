
class Big5Exception(Exception):
    pass


class Big5EncodeError(Big5Exception):
    obj: str
    position: int
    reason: str

    def __init__(self, obj: str, position: int, reason: str) -> None:
        self.obj = obj
        self.position = position
        self.reason = reason

    def __str__(self) -> str:
        return f"'big5' codec can't encode character '\\u{ord(self.obj):x}' in position {self.position}: {self.reason}"


class Big5DecodeError(Big5Exception):
    obj: bytes
    position: int
    reason: str

    def __init__(self, obj: bytes, position: int, reason: str) -> None:
        self.obj = obj
        self.position = position
        self.reason = reason

    def __str__(self) -> str:
        if len(self.obj) <= 1:
            return f"'big5' codec can't decode byte 0x{self.obj[0]:x} in position {self.position}: {self.reason}"
        else:
            return f"'big5' codec can't decode bytes in position {self.position}-{self.position + len(self.obj) - 1}: {self.reason}"


def encode(cs: str) -> bytes:
    bs = bytearray()
    for position, c in enumerate(cs):
        match c:
            case '〸':  # 0x3038
                bs.extend(b'\xa2\xcc')
            case '〹':  # 0x3039
                bs.extend(b'\xa2\xcd')
            case '〺':  # 0x303A
                bs.extend(b'\xa2\xce')
            case '十':  # 0x5341
                bs.extend(b'\xa4\x51')
            case '卄':  # 0x5344
                # Big5 不包含汉字的 '卄'
                raise Big5EncodeError(c, position, 'illegal multibyte sequence')
            case '卅':  # 0x5345
                bs.extend(b'\xa4\xca')
            case '／':  # 0xFF0F
                bs.extend(b'\xa1\xfe')
            case '＼':  # 0xFF3C
                bs.extend(b'\xa2\x40')
            case '∕':  # 0x2215
                bs.extend(b'\xa2\x41')
            case '﹨':  # 0xFE68
                bs.extend(b'\xa2\x42')
            case _:
                try:
                    bs.extend(c.encode('big5'))
                except UnicodeEncodeError as e:
                    raise Big5EncodeError(c, position, e.reason) from e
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

        match bc:
            case b'\xa2\xcc':
                cs.append('〸')  # 0x3038
            case b'\xa2\xcd':
                cs.append('〹')  # 0x3039
            case b'\xa2\xce':
                cs.append('〺')  # 0x303A
            case b'\xa4\x51':
                cs.append('十')  # 0x5341
            case b'\xa4\xca':
                cs.append('卅')  # 0x5345
            case b'\xa1\xfe':
                cs.append('／')  # 0xFF0F
            case b'\xa2\x40':
                cs.append('＼')  # 0xFF3C
            case b'\xa2\x41':
                cs.append('∕')  # 0x2215
            case b'\xa2\x42':
                cs.append('﹨')  # 0xFE68
            case _:
                try:
                    cs.append(bc.decode('big5'))
                except UnicodeDecodeError as e:
                    raise Big5DecodeError(bytes(bc), passed, e.reason) from e
        passed += len(bc)
    return ''.join(cs)


def query_code(c: str) -> int:
    if len(c) != 1:
        raise Big5Exception('must be one character')
    try:
        bs = encode(c)
    except Big5EncodeError as e:
        raise Big5Exception(f"'\\u{ord(c):x}' is not a 'big5' character") from e
    if len(bs) == 1:
        raise Big5Exception(f"'\\u{ord(c):x}' is a ascii character")
    code = int(f'{bs[0]:02x}{bs[1]:02x}', 16)
    return code


def query_chr(code: int) -> str:
    if not 0x0100 <= code <= 0xFFFF:
        raise Big5Exception("'code' must be a two-byte value between 0x0100 and 0xFFFF")
    try:
        c = decode(code.to_bytes(2, 'big'))
    except Big5DecodeError as e:
        raise Big5Exception(f"'big5' code 0x{code:04X} is undefined") from e
    if len(c) != 1:
        raise Big5Exception(f"'big5' code 0x{code:04X} is undefined")
    return c


def get_categories() -> list[str]:
    return ['other', 'level-1', 'level-2']


def query_category(c: str) -> str | None:
    if len(c) != 1:
        raise ValueError('must be one character')
    try:
        code = query_code(c)
    except Big5Exception:
        return None
    if 0xA140 <= code <= 0xA3BF:
        return 'other'
    elif 0xA440 <= code <= 0xC67E:
        return 'level-1'
    elif 0xC940 <= code <= 0xF9D5:
        return 'level-2'
    else:
        return None


def _build_alphabet_by_codes_between(code_start: int, code_end: int) -> list[str]:
    alphabet = []
    for code in range(code_start, code_end + 1):
        try:
            c = query_chr(code)
            alphabet.append(c)
        except Big5Exception:
            pass
    return alphabet


_ALPHABET_OTHER = _build_alphabet_by_codes_between(0xA140, 0xA3BF)
_ALPHABET_LEVEL_1 = _build_alphabet_by_codes_between(0xA440, 0xC67E)
_ALPHABET_LEVEL_2 = _build_alphabet_by_codes_between(0xC940, 0xF9D5)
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
