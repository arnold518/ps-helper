"""Find input files, their expected answers, and compare outputs."""

import math
import re

INPUT = re.compile(r'in\d*|.+\.in|(sample_)?input[._]?\d*\.txt')


def natural(name):
    return [(0, int(part), '') if part.isdecimal() else (1, 0, part)
            for part in re.findall(r'\d+|\D+', name)]


def find_inputs(folder):
    paths = [path for path in folder.iterdir() if INPUT.fullmatch(path.name) and path.is_file()]
    return sorted(paths, key=lambda path: natural(path.name))


def answer_for(path):
    """The expected answer beside an input, or None.

    A bare `out`, `out2` is not used: in existing folders it is the program's
    own output, redirected there by hand.
    """
    name = path.name
    if name.endswith('.in'):
        candidates = [name[:-3] + '.ans', name[:-3] + '.out']
    elif name.endswith('.txt'):
        candidates = [name.replace('input', 'output')]
    else:
        candidates = ['ans' + name[2:]]
    for candidate in candidates:
        if path.with_name(candidate).is_file():
            return path.with_name(candidate)
    return None


def same_token(expected, actual, eps):
    if expected == actual:
        return True
    if eps is None:
        return False
    try:
        a, b = float(expected), float(actual)
    except ValueError:
        return False
    return math.isfinite(a) and math.isfinite(b) and abs(a - b) <= eps * max(1.0, abs(a))


def first_difference(expected, actual, eps=None):
    """Compare by tokens. Return None, or a message locating the difference."""
    want = [(token, number) for number, line in enumerate(expected.splitlines(), 1) for token in line.split()]
    got = [(token, number) for number, line in enumerate(actual.splitlines(), 1) for token in line.split()]
    for (a, _), (b, line) in zip(want, got):
        if not same_token(a, b, eps):
            return f'output line {line}: expected {shorten(a)}, got {shorten(b)}'
    if len(got) < len(want):
        token, line = want[len(got)]
        return f'output ends early: answer line {line} has {shorten(token)}'
    if len(got) > len(want):
        token, line = got[len(want)]
        return f'extra output on line {line}: {shorten(token)}'
    return None


def shorten(token):
    return token if len(token) <= 40 else token[:37] + '...'
