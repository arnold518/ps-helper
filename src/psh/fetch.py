"""Get samples, the problem's type and its grader from ps-checklist."""

import time

from . import PshError, account, samples
from .folders import read_settings, write_new, write_setting
from .push import GRADERS, is_untouched, sources

WAIT = 90
# Kinds that have no input files to test with.
NO_SAMPLES = ('interactive', 'communication', 'output_only')


class Offline(PshError):
    pass


def stored(problems):
    """What ps-checklist has already, by problem ID."""
    found = {}
    for start in range(0, len(problems), 100):
        found |= account.call('/problem/testing', {'problemIds': problems[start:start + 100]})
    return found


def is_enough(parts):
    return 'samples' in parts or parts.get('type', {}).get('data', {}).get('kind') in NO_SAMPLES


def from_judge(problem):
    """Have ps-checklist read the judge page. It keeps the result for the next time."""
    deadline = time.monotonic() + WAIT
    body = {'problemId': problem}
    while True:
        reply = account.exchange('/problem/testing/fetch', body)
        if 'data' in reply:
            return reply['data']
        # The API sends a message only when the crawler is offline.
        if message := reply['job'].get('message'):
            raise Offline(message)
        if time.monotonic() > deadline:
            raise PshError('the crawler has not answered yet; run psh fetch again later')
        body['jobId'] = reply['job']['jobId']
        time.sleep(1)


def write_samples(folder, found):
    """Write new samples as 1.in and 1.ans. Return how many inputs or answers were new.

    A file with anything in it is never changed.
    """
    written, number = 0, 1
    for sample in found:
        given = sample['input'].encode()
        answer = None if sample['output'] is None else sample['output'].encode()
        same = next((path for path in samples.find_inputs(folder) if path.read_bytes().split() == given.split()), None)
        if same is None:
            while not is_free(folder / f'{number}.in'):
                number += 1
            same = folder / f'{number}.in'
            same.write_bytes(given)
            written += 1
        elif answer is not None and not samples.beside(same, 'ans').exists():
            written += 1
        if answer is not None:
            write_new(samples.beside(same, 'ans'), answer)
    return written


def is_free(path):
    """Whether an input can go here: nothing is there, or only the empty 1.in of psh new."""
    if path.is_symlink() or samples.beside(path, 'ans').exists():
        return False
    return not path.exists() or path.is_file() and samples.is_empty(path)


def write_about(folder, title, address, info):
    """Write what is known about the problem in psh.toml. A line that is there already stays."""
    values = {
        'title': title,
        'problem': address,
        'type': info.get('kind'),
        'special_judge': info.get('specialJudge'),
        'tolerance': info.get('tolerance'),
        'time': info['timeMs'] / 1000 if 'timeMs' in info else None,
        'memory': info.get('memoryMb'),
    }
    settings = read_settings(folder)
    # Each new line goes on top.
    for key, value in reversed(values.items()):
        if value is not None and key not in settings:
            write_setting(folder, key, value)


def write_grader(folder, files, template):
    """Write the grader and its headers. Return the names that were new.

    ps-checklist calls the grader grader.cpp. Any other .cpp file is then an example solution,
    such as fish.cpp: a start for one that is not written yet. It is marked, so that psh push can
    tell whether it was changed. Without grader.cpp, the files are a library for main.cpp.
    """
    names = [file['name'] for file in files]
    started = not all(is_untouched(folder / name, template) for name in sources(folder))
    written = []
    for file in files:
        path, data = folder / file['name'], file['text'].encode()
        # The API checks names too, but this decides where a file is written.
        if path.name != file['name'] or file['name'].startswith('.'):
            raise PshError(f'{file["name"]} is not a file name')
        example = 'grader.cpp' in names and path.suffix == '.cpp' and path.name != 'grader.cpp'
        if example and started or not write_new(path, data):
            continue
        if example:
            try:
                samples.mark(path, data)
            except OSError:
                pass
        written.append(path.name)
    if 'solution' not in read_settings(folder):
        # Say which files are the solution, rather than guess it from their names.
        solution = [name for name in written if name.endswith('.cpp') and name != 'grader.cpp']
        if 'grader.cpp' not in names:
            solution = ['main.cpp'] if (folder / 'main.cpp').is_file() else []
        if solution:
            write_setting(folder, 'solution', solution)
    return written


def write_all(folder, title, address, parts, template):
    """Write everything that was found. Return a short description."""
    grader = parts.get('grader', {}).get('data')
    new = write_grader(folder, grader, template) if grader else []
    write_about(folder, title, address, parts.get('type', {}).get('data', {}))
    kind = read_settings(folder).get('type', 'batch')
    words = [kind.replace('_', ' ')] if kind != 'batch' else []
    if grader:
        words.append(f'new files: {" ".join(new)}' if new else 'grader already here')
    elif kind == 'grader' and not any((folder / f'{name}.cpp').exists() for name in GRADERS):
        words.append('ps-checklist does not have its grader')
    if found := parts.get('samples', {}).get('data'):
        new = write_samples(folder, found)
        words.append(f'{len(found)} sample{"s" * (len(found) > 1)}' + ('' if new else ', already here'))
    return ', '.join(words)
