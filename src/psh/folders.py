"""Create contest folders: YYYYMMDD/AA/main.cpp."""

import os
import re
import string
import tomllib
from datetime import date, datetime
from itertools import count
from pathlib import Path

from . import PshError

PACKAGED_TEMPLATE = Path(__file__).with_name('template.cpp')


def config_dir():
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'psh'


def load_config():
    path = config_dir() / 'config.toml'
    try:
        config = tomllib.loads(path.read_text())
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise PshError(f'{path}: {error}') from None
    practice = config.get('practice')
    if practice is not None and not isinstance(practice, str):
        raise PshError(f'{path}: practice must be a folder path in quotes')
    return config


def folder_names(problems):
    """['3'] -> AA BB CC; ['a', 'B1'] -> AA B1."""
    if len(problems) == 1 and problems[0].isdecimal():
        number = int(problems[0])
        if not 1 <= number <= 26:
            raise PshError('The number of problems must be from 1 to 26.')
        return [letter * 2 for letter in string.ascii_uppercase[:number]]
    names = []
    for label in problems:
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', label):
            raise PshError(f'"{label}" is not a problem label. Use a number, or labels such as A B C1.')
        name = label.upper() * 2 if len(label) == 1 else label
        if name not in names:
            names.append(name)
    return names


def is_dated(name):
    """Whether a folder name starts with a real date, such as 20261228-mock."""
    match = re.match(r'(\d{8})(?!\d)', name)
    try:
        return bool(match and datetime.strptime(match[1], '%Y%m%d'))
    except ValueError:
        return False


def new_contest_folder(name=None):
    """Make the folder for a new contest. Never reuse an existing one."""
    here = Path.cwd()
    practice = load_config().get('practice')
    if practice:
        root = Path(practice).expanduser()
    else:
        # From inside a contest, make the new one beside it.
        root = next((path.parent for path in (here, *here.parents) if is_dated(path.name)), here)
    if not root.is_dir():
        raise PshError(f'The practice folder {root} does not exist.')
    if name is not None:
        if name in ('', '.', '..') or '/' in name:
            raise PshError('The folder name must be a single name.')
        try:
            (root / name).mkdir()
        except FileExistsError:
            raise PshError(f'{root / name} already exists. Use psh add inside it to add problems.') from None
        return root / name
    today = date.today().strftime('%Y%m%d')
    for number in count(1):
        folder = root / (today if number == 1 else f'{today}-{number}')
        try:
            folder.mkdir()
        except FileExistsError:
            continue
        return folder


def is_contest(folder):
    """A dated folder, or one whose subfolders hold solutions (a named contest)."""
    return is_dated(folder.name) or any(not is_dated(path.parent.name) for path in folder.glob('*/main.cpp'))


def current_contest():
    """The contest folder we are in, from it or from one of its problems."""
    here = Path.cwd()
    for folder in (here, here.parent):
        if is_contest(folder):
            return folder
    raise PshError('This is not a contest folder. Go into one, or start one with psh new.')


def find_template(folder):
    for path in (folder / 'template.cpp', config_dir() / 'template.cpp'):
        if path.is_file():
            return path
    return PACKAGED_TEMPLATE


def write_new(path, content):
    """Write a file only if nothing is there. Return whether it was written."""
    try:
        with open(path, 'xb') as file:
            file.write(content)
    except FileExistsError:
        return False
    return True


def add_problems(folder, names):
    """Create missing problem folders. Return the names that were new."""
    template = find_template(folder).read_bytes()
    new = []
    for problem in names:
        path = folder / problem
        if not path.exists():
            new.append(problem)
        path.mkdir(exist_ok=True)
        # A folder with a solution or inputs already in it is left alone.
        if any(path.iterdir()):
            continue
        write_new(path / 'main.cpp', template)
        write_new(path / '1.in', b'')
    return new
