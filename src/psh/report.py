"""Run a program on its inputs and print what happened."""

import re
import shutil
import sys

from . import runner, samples

SHOWN_LINES = 40
SHOWN_CHARACTERS = 4000


def color(text, code):
    return f'\033[{code}m{text}\033[0m' if sys.stdout.isatty() else text


def show(title, data):
    """Print a labelled, indented block, shortened when long."""
    text = data.decode('utf-8', 'replace').rstrip('\n')
    lines = text[:SHOWN_CHARACTERS].split('\n')[:SHOWN_LINES]
    cut = len('\n'.join(lines)) < len(text)
    print(color(f'  {title}', 36) + ('' if text else color('  (empty)', 2)))
    if text:
        print('\n'.join(f'    {line}' for line in lines))
    if cut:
        print(color(f'    ... ({len(data)} bytes in total)', 2))


def heading(name, label, shade, facts):
    """A line across the terminal, so that each testcase is easy to find."""
    width = min(shutil.get_terminal_size().columns, 100)
    fill = '─' * max(3, width - len(f'── {name}  {label}  {facts} '))
    print(f'{color("──", 2)} {color(name, 1)}  {color(label, shade)}  {color(f"{facts} {fill}", 2)}')


def run_inputs(program, inputs, args, names, compile_checked, problem=None):
    """Return 1 if any input failed, otherwise 0. problem is what psh.toml says about the problem."""
    problem = problem or {}
    eps = args.eps or problem.get('tolerance')
    memory = args.memory * 2**20
    if names[0] or names[1]:
        opened = ' '.join(dict.fromkeys([*names[0], *names[1]]))
        print(color(f'The program opens {opened}, so each input runs in a temporary folder.', 2))
    passed, failed, unknown, different, unsaved = [], [], [], [], []
    checked = None
    for path in inputs:
        result = runner.execute(program, path, args.time, memory, args.check, names)
        if not samples.save_output(path, result.output):
            unsaved.append(samples.beside(path, 'out').name)
        # Linux counts psh's own memory at the moment it starts the program,
        # so small values are not the program's.
        megabytes = result.memory / 2**20
        facts = f'{result.seconds * 1000:.0f} ms, ' + (f'{megabytes:.0f} MB' if megabytes >= 32 else '< 32 MB')
        over = [f'{limit:g} {unit}' for used, limit, unit in ((result.seconds, problem.get('time'), 's'),
                (megabytes, problem.get('memory'), 'MB')) if limit and used > limit]
        if over and result.status == 'ok':
            facts += f', OVER THE LIMIT of {" and ".join(over)}'
        if samples.is_empty(path):
            facts += ', the input is empty'
        # Several outputs of an output-only problem are right, and get different scores.
        answer = samples.answer_for(path) if problem.get('type') != 'output_only' else None
        difference = None
        if result.status != 'ok':
            labels = {'time': 'TIME LIMIT', 'output': 'OUTPUT LIMIT', 'crash': 'CRASH'}
            label, shade, group = f'{labels[result.status]} ({result.detail})', 31, failed
        elif answer is None:
            label = 'not compared' if problem.get('type') == 'output_only' else 'no answer file'
            shade, group = 33, unknown
        else:
            difference = samples.first_difference(answer.read_text(errors='replace'),
                                                  result.output.decode('utf-8', 'replace'), eps)
            if not difference:
                label, shade, group = 'OK', 32, passed
            elif problem.get('special_judge'):
                label, shade, group = 'DIFFERENT, maybe also right', 33, different
            else:
                label, shade, group = 'WRONG', 31, failed
        group.append(path.name)
        heading(path.name, label, shade, facts)
        if group is not passed:
            if difference:
                print(f'  {difference}')
            show('input', path.read_bytes())
            if answer:
                show('expected', answer.read_bytes())
            show('output', result.output)
        if result.errors:
            show('stderr', result.errors)
        if result.status == 'crash' and result.by_signal and not args.check:
            checked = checked or compile_checked()
            if checked:
                explain_crash(runner.execute(checked, path, args.time * 3, memory, True, names))
        if group is not passed or result.errors:
            print()
    if len(inputs) > 1:
        parts = [f'{len(passed)} OK']
        parts += [f'{len(group)} {word}: {" ".join(group)}' for group, word in
                  ((failed, 'failed'), (different, 'different'), (unknown, 'not compared' if problem.get('type') == 'output_only' else 'without an answer')) if group]
        print(color(', '.join(parts), 31 if failed else 33 if unknown or different else 32))
    if unsaved:
        print(color(f'Not saved, because psh did not write the file there: {" ".join(unsaved)}. '
                    'If it is an expected answer, rename it to .ans, or ans for out.', 2))
    return 1 if failed else 0


def explain_crash(result):
    """Show the useful lines of the checked run: the error, and where in the user's files."""
    text = result.errors.decode('utf-8', 'replace')
    error = re.search(r'^.*(?:runtime error:|ERROR: \w+Sanitizer:|Assertion .* failed|hard rss limit).*$', text, re.M)
    if result.status == 'ok' or not error:
        print(color('  The checks of psh run -g found nothing more about this crash.', 2))
        return
    # Frames of the standard library are not useful to see here.
    places = re.findall(r'^\s*#\d+ \S+ in (.+?) (/\S+?:\d+)', text[error.start():], re.M)
    places = [f'{function}  {place.rsplit("/", 1)[1]}' for function, place in places
              if not place.startswith('/usr/') and '/libsanitizer/' not in place and '/sysdeps/' not in place]
    # Drop the process number, and the long type names before an assertion.
    message = re.sub(r'^==\d+==\s*|^.*(?=Assertion )', '', error[0].strip())
    lines = [message, *list(dict.fromkeys(places))[:5]]
    show('checks', '\n'.join(lines).encode())
