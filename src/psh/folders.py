"""Contest folders, YYYYMMDD/AA/main.cpp, and their psh.toml files."""

import json
import os
import re
import string
import tomllib
from datetime import date, datetime
from itertools import count
from pathlib import Path

from . import PshError

KINDS = ('batch', 'grader', 'interactive', 'communication', 'output_only')
# What psh fetch writes about a problem. Another problem makes all of it wrong.
ABOUT = ('title', 'problem', 'type', 'special_judge', 'tolerance')
# The limits of psh run, in seconds and MB.
LIMITS = {'time': 10, 'memory': 1024}
PACKAGED_TEMPLATE = Path(__file__).with_name('template.cpp')


def config_dir():
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'psh'


def config_path():
    return config_dir() / 'config.toml'


def check_number(path, settings, key):
    value = settings.get(key, 1)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value < 10**6:
        raise PshError(f'{path}: {key} must be a positive number')


def load_config():
    path = config_path()
    try:
        config = tomllib.loads(path.read_text())
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise PshError(f'{path}: {error}') from None
    practice = config.get('practice')
    if practice is not None and not isinstance(practice, str):
        raise PshError(f'{path}: practice must be a folder path in quotes')
    for key in LIMITS:
        check_number(path, config, key)
    return config


def read_settings(folder):
    path = folder / 'psh.toml'
    try:
        settings = tomllib.loads(path.read_text())
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise PshError(f'{path}: {error}') from None
    for key, form in (('contest', 'a link'), ('problem', 'a link'), ('title', 'text')):
        if not isinstance(settings.get(key, ''), str):
            raise PshError(f'{path}: {key} must be {form} in quotes')
    names = settings.get('solution', [])
    if not isinstance(names, list) or not all(isinstance(name, str) and Path(name).name == name for name in names):
        raise PshError(f'{path}: solution must be a list of file names, such as ["fish.cpp"]')
    if settings.get('type', 'batch') not in KINDS:
        raise PshError(f'{path}: type must be one of {", ".join(KINDS)}')
    if not isinstance(settings.get('special_judge', False), bool):
        raise PshError(f'{path}: special_judge must be true or false')
    check_number(path, settings, 'tolerance')
    return settings


def write_setting(folder, key, value):
    """Set one line of psh.toml, or remove it for None."""
    write_line(folder / 'psh.toml', read_settings(folder), key, value)


def write_config(key, value):
    """The same for config.toml."""
    settings = load_config()
    config_dir().mkdir(parents=True, exist_ok=True)
    write_line(config_path(), settings, key, value)


def write_line(path, settings, key, value):
    """Change one line of a settings file and keep the rest as it is."""
    if value is None and key not in settings:
        return
    expected = {**settings, key: value}
    if value is None:
        del expected[key]
    text = path.read_text() if path.exists() else ''
    # JSON writes text, numbers and true as TOML does.
    line = '' if value is None else f'{key} = {json.dumps(value, ensure_ascii=False)}\n'
    changed, count = re.subn(rf'(?m)^[ \t]*{key}[ \t]*=.*(\n|\Z)', lambda match: line, text, count=1)
    if not count:
        changed = line + text
    try:
        correct = tomllib.loads(changed) == expected
    except tomllib.TOMLDecodeError:
        correct = False
    if not correct:
        raise PshError(f'{path} could not be changed safely. '
                       + (f'Write this line in it: {line.strip()}' if line else f'Remove its line for {key}.'))
    temporary = path.with_name(f'.{path.name}.new')
    temporary.write_text(changed)
    os.replace(temporary, path)


def forget_problem(folder):
    """Remove what psh.toml says about a problem that this folder no longer is."""
    for key in ABOUT:
        if key in read_settings(folder):
            write_setting(folder, key, None)


def folder_name(label):
    """The folder of a problem: A is AA, and C1 is C1."""
    return label.upper() * 2 if re.fullmatch('[A-Za-z]', label) else label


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
        name = folder_name(label)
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


def is_marked_contest(folder):
    return is_dated(folder.name) or 'contest' in read_settings(folder)


def is_contest(folder):
    """A dated or linked folder, or one whose subfolders hold solutions (a named contest)."""
    if is_marked_contest(folder):
        return True
    # A problem can have solutions in subfolders too, such as AA/brute/main.cpp.
    if is_marked_contest(folder.parent) or (folder / 'main.cpp').exists():
        return False
    return any(not is_dated(path.parent.name) for path in folder.glob('*/main.cpp'))


def is_problem(folder):
    """A folder in a contest, or any other folder with a solution."""
    return not is_contest(folder) and (is_marked_contest(folder.parent) or any(folder.glob('*.cpp')))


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
