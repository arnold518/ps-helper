"""Find which problem each folder is, and its solution files."""

import re
from pathlib import Path

from . import PshError, samples
from .folders import folder_name, read_settings
from .link import find

GRADERS = {'grader', 'stub'}
MAX_FILES = 10
MAX_BYTES = 262144
HOW_TO_LINK = ('This folder is not linked. Link it to its contest, or to a single problem, for example:\n'
               '  psh link https://codeforces.com/gym/105789')


class SeveralFiles(PshError):
    pass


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
    matches = [key for key, label in names.items() if folder.name.upper() == folder_name(label).upper()]
    if len(matches) != 1:
        raise PshError('no such problem in this contest; go into it and link it with psh link')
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
        raise SeveralFiles(f'several .cpp files; put solution = ["{found[0]}"] in its psh.toml')
    return found


def is_untouched(path, template):
    """Whether this is still the template, or the example solution that psh fetch wrote."""
    return path.read_text(errors='replace').split() in ([], template.split()) or samples.is_ours(path)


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
    if all(is_untouched(folder / name, template) for name in solution_names(folder)):
        return None
    return files
