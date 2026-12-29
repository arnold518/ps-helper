"""What a program's source says: whether it has main(), and which files it opens."""

import re
from pathlib import Path

# Strings are matched first, so that // inside one does not start a comment.
TOKENS = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/', re.S)
OPENED = (
    re.compile(r'\b(?:freopen|fopen)\s*\(\s*"([^"\\/]+)"\s*,\s*"([rwa])'),
    re.compile(r'\b(ifstream|ofstream)\s*\w*\s*[({]\s*"([^"\\/]+)"'),
)


def code(path, strings=True):
    """The text without comments, and without strings if asked."""
    def keep(match):
        return match[0] if strings and match[0][0] in '"\'' else ' '
    return TOKENS.sub(keep, path.read_text(errors='replace'))


def has_main(path):
    return bool(re.search(r'\bmain\s*\(', code(path, strings=False)))


def with_grader(paths):
    """Add the grader.cpp beside the solution if the solution has no main()."""
    grader = paths[0].parent / 'grader.cpp'
    if grader.is_file() and grader.resolve() not in [path.resolve() for path in paths] \
            and not any(has_main(path) for path in paths):
        return [*paths, grader]
    return paths


def fixed_names(paths):
    """The file names that the program reads and writes, such as horses.in and horses.out."""
    reads, writes = [], []
    for path in paths:
        text = code(path)
        found = [(name, mode == 'r') for name, mode in OPENED[0].findall(text)]
        found += [(name, kind == 'ifstream') for kind, name in OPENED[1].findall(text)]
        for name, is_read in found:
            names = reads if is_read else writes
            if name not in names and Path(name).name == name:
                names.append(name)
    return reads, writes
