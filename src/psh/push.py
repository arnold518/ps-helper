"""Find which problem each folder is, and its solution files."""

import re
import tomllib
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from . import PshError, folders

GRADERS = {'grader', 'stub'}
MAX_FILES = 10
MAX_BYTES = 262144
HOW_TO_LINK = ('This folder is not linked. Put the contest link in psh.toml in the contest folder, for example:\n'
               '  contest = "https://codeforces.com/gym/105789"\n'
               'or, for a single problem, in the problem folder:\n'
               '  problem = "https://codeforces.com/contest/954/problem/G"')


def read_settings(folder):
    path = folder / 'psh.toml'
    try:
        settings = tomllib.loads(path.read_text())
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise PshError(f'{path}: {error}') from None
    for key in ('contest', 'problem'):
        if not isinstance(settings.get(key, ''), str):
            raise PshError(f'{path}: {key} must be a link in quotes')
    names = settings.get('solution', [])
    if not isinstance(names, list) or not all(isinstance(name, str) and Path(name).name == name for name in names):
        raise PshError(f'{path}: solution must be a list of file names, such as ["fish.cpp"]')
    return settings


def link_key(link, kind):
    """One form for the different links to the same contest or problem."""
    link = link.strip()
    parts = urlsplit(link if '://' in link else 'https://' + link)
    host = (parts.hostname or '').removeprefix('www.')
    path = parts.path.rstrip('/')
    if host == 'codeforces.com':
        path = re.sub(r'^/problemset/problem/(\d+)/(\w+)$', r'/contest/\1/problem/\2', path)
        path = re.sub(r'^/problemset/gymProblem/(\d+)/(\w+)$', r'/gym/\1/problem/\2', path)
        if kind == 'problem':
            path = re.sub(r'/problem/\w+$', lambda match: '/problem/' + match[0][9:].upper(), path)
    elif host == 'qoj.ac' and kind == 'problem':
        path = re.sub(r'^/contest/\d+/problem/', '/problem/', path)
    elif host == 'doj.kr':
        path = re.sub(r'^/(en|ko)/', '/', path)
    if kind == 'contest' and host in ('codeforces.com', 'qoj.ac', 'atcoder.jp'):
        path = re.sub(r'^(/(?:contest|contests|gym)/[^/]+)/.*$', r'\1', path)
    return host + path


def find(entries, link, kind):
    key = link_key(link, kind)
    found = [entry for entry in entries if any(
        value and name != 'standings' and link_key(value, kind) == key for name, value in entry['link'].items())]
    if not found:
        raise PshError(f'{link} is not in your ps-checklist. Add the contest on the site first.')
    if len(found) > 1:
        raise PshError(f'{link} matches several {kind}s in ps-checklist. Use a judge link.')
    return found[0]


def practice_for(state, contest, folder):
    """The practice record of this contest nearest to the folder's date."""
    if not folders.is_dated(folder.name):
        return None
    day = datetime.strptime(folder.name[:8], '%Y%m%d')
    records = [(abs((datetime.strptime(record['date'], '%Y-%m-%d') - day).days), record['id'])
               for record in state['practiceRecords'] if record['contestId'] == contest['id']]
    # Judge sync uses UTC dates, which can be a day away.
    return min(((away, name) for away, name in records if away <= 1), default=(0, None))[1]


def linked_folders(here):
    """Return the contest folder and its link, or None, and the problem folders to save."""
    if link := read_settings(here).get('contest'):
        problems = sorted(path for path in here.iterdir() if path.is_dir() and not path.name.startswith('.')
                          and (sources(path) or 'problem' in read_settings(path)))
        if not problems:
            raise PshError('There are no problem folders with .cpp files here.')
        return here, link, problems
    link = read_settings(here.parent).get('contest')
    if not link and not read_settings(here).get('problem'):
        raise PshError(HOW_TO_LINK)
    return here.parent, link, [here]


def problem_for(state, contest, folder):
    """Return the problem's ID and label, and whether it is in the contest."""
    members = (contest or {}).get('problems') or []
    if link := read_settings(folder).get('problem'):
        problem = find(state['catalog']['problems'], link, 'problem')
        label = next((entry['index'] for entry in members if entry['problemId'] == problem['id']), None)
        return problem['id'], label or problem['title'], label is not None
    # Folder AA is problem A.
    names = {entry['problemId']: str(entry['index']) for entry in members}
    matches = [key for key, label in names.items()
               if folder.name.upper() == (label * 2 if len(label) == 1 else label).upper()]
    if len(matches) != 1:
        raise PshError('no such problem in this contest; put problem = "link" in its psh.toml')
    return matches[0], names[matches[0]], True


def sources(folder):
    return sorted(path.name for path in folder.iterdir() if path.suffix in ('.cpp', '.cc') and path.is_file())


def solution_names(folder):
    if names := read_settings(folder).get('solution'):
        return names
    found = [name for name in sources(folder) if Path(name).stem.lower() not in GRADERS]
    # A grader problem has fish.h for fish.cpp, or Alicelib.h for Alice.cpp.
    stems = {path.stem.removesuffix('lib') for path in folder.glob('*.h')}
    if named := [name for name in found if Path(name).stem in stems]:
        return named
    if 'main.cpp' in found:
        return ['main.cpp']
    if len(found) > 1:
        raise PshError(f'several .cpp files; put solution = ["{found[0]}"] in its psh.toml')
    return found


def read_solution(folder, template):
    """Return the files to save, or None if there is nothing to save yet."""
    files, total = [], 0
    for name in solution_names(folder):
        try:
            data = (folder / name).read_bytes()
            text = data.decode()
        except OSError as error:
            raise PshError(f'{name}: {error.strerror}') from None
        except UnicodeDecodeError:
            raise PshError(f'{name} is not UTF-8 text') from None
        if '\0' in text or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.+-]{0,99}', name):
            raise PshError(f'{name}: ps-checklist cannot store this name or text')
        total += len(data)
        files.append({'name': name, 'text': text})
    if len(files) > MAX_FILES or total > MAX_BYTES:
        raise PshError('too large; the limit is 10 files and 256 KB')
    if all(file['text'].split() in ([], template.split()) for file in files):
        return None
    return files
