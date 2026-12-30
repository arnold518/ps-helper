"""Find input files, their expected answers, and compare outputs."""

import hashlib
import math
import os
import re
import tempfile

INPUT = re.compile(r'in\d*|\d+\.in')
MARK = 'user.psh.sha256'
WHOLE = re.compile(r'[+-]?[0-9]+')
NUMBER = re.compile(r'[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?')
EPS = 1e-6


def natural(name):
    return [(0, int(part), '') if part.isdecimal() else (1, 0, part)
            for part in re.findall(r'\d+|\D+', name)]


def find_inputs(folder):
    paths = [path for path in folder.iterdir() if INPUT.fullmatch(path.name) and path.is_file()]
    return sorted(paths, key=lambda path: natural(path.name))


def is_empty(path):
    return path.stat().st_size < 4096 and not path.read_bytes().strip()


def beside(path, kind):
    """The file of an input: 1.in has 1.ans and 1.out, and in2 has ans2 and out2."""
    if re.fullmatch(r'in\d*', path.name):
        return path.with_name(kind + path.name[2:])
    stem = path.stem if path.suffix in ('.in', '.txt') else path.name
    return path.with_name(f'{stem}.{kind}')


def answer_for(path):
    answer = beside(path, 'ans')
    return answer if answer.is_file() else None


def save_output(path, output):
    """Write the program's output beside its input. Return whether it was written.

    The file carries a checksum, so one that the user wrote or changed, such as
    an expected answer called 1.out, is recognized and left alone.
    """
    target = beside(path, 'out')
    if target.is_symlink() or target.exists() and not is_ours(target):
        return False
    handle, temporary = tempfile.mkstemp(dir=target.parent, prefix='.psh-')
    try:
        with os.fdopen(handle, 'wb') as file:
            file.write(output)
        os.chmod(temporary, 0o644)
        mark(temporary, output)
        os.replace(temporary, target)
    except BaseException as error:
        os.unlink(temporary)
        if isinstance(error, OSError):
            return False
        raise
    return True


def checksum(data):
    return hashlib.sha256(data).hexdigest().encode()


def mark(path, data):
    """Note that psh wrote this file."""
    os.setxattr(path, MARK, checksum(data))


def is_ours(path):
    """Whether psh wrote this file and nothing changed it since."""
    try:
        return os.getxattr(path, MARK) == checksum(path.read_bytes())
    except OSError:
        return False


def same_token(expected, actual, eps):
    """Compare two words. Decimals may differ a little, but whole numbers never.

    With eps, a decimal is also accepted for a whole number: 3.0000001 for 3.
    """
    if expected == actual:
        return True
    if not (NUMBER.fullmatch(expected) and NUMBER.fullmatch(actual)):
        return False
    if WHOLE.fullmatch(expected) and (eps is None or WHOLE.fullmatch(actual)):
        return False
    a, b = float(expected), float(actual)
    return math.isfinite(a) and math.isfinite(b) and abs(a - b) <= (eps or EPS) * max(1.0, abs(a))


def first_difference(expected, actual, eps=None):
    """Compare by tokens. Return None, or a message locating the difference."""
    want = [(token, number) for number, line in enumerate(expected.splitlines(), 1) for token in line.split()]
    got = [(token, number) for number, line in enumerate(actual.splitlines(), 1) for token in line.split()]
    for (a, _), (b, line) in zip(want, got):
        if not same_token(a, b, eps):
            hint = ' (psh run -e 1e-6 accepts this)' if eps is None and same_token(a, b, EPS) else ''
            return f'output line {line}: expected {shorten(a)}, got {shorten(b)}{hint}'
    if len(got) < len(want):
        token, line = want[len(got)]
        return f'output ends early: answer line {line} has {shorten(token)}'
    if len(got) > len(want):
        token, line = got[len(want)]
        return f'extra output on line {line}: {shorten(token)}'
    return None


def shorten(token):
    return token if len(token) <= 40 else token[:37] + '...'
