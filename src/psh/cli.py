"""The psh command."""

import argparse
import getpass
import subprocess
import sys
from pathlib import Path

from . import PshError, account, folders, push, runner, samples

SHOWN_LINES = 40
SHOWN_CHARACTERS = 4000


def color(text, code):
    return f'\033[{code}m{text}\033[0m' if sys.stdout.isatty() else text


def show(title, data):
    text = data.decode('utf-8', 'replace').rstrip('\n')
    lines = text[:SHOWN_CHARACTERS].split('\n')[:SHOWN_LINES]
    cut = len('\n'.join(lines)) < len(text)
    if title:
        print(color(title, 2))
    print('\n'.join(lines))
    if cut:
        print(color(f'... ({len(data)} bytes in total)', 2))


def command_new(args):
    names = folders.folder_names(args.problems)
    folder = folders.new_contest_folder(args.name)
    folders.add_problems(folder, names)
    print(f'Created {" ".join(names)} in {folder}')
    print(f'cd {folder}')
    return 0


def command_add(args):
    if args.problems[0].isdecimal():
        raise PshError('Name the problems to add, for example: psh add D E')
    names = folders.folder_names(args.problems)
    folder = folders.current_contest()
    new = folders.add_problems(folder, names)
    if new:
        print(f'Created {" ".join(new)} in {folder}')
    if len(new) < len(names):
        print(f'Already there: {" ".join(name for name in names if name not in new)}')
    return 0


def command_run(args):
    sources, inputs = [], []
    for name in args.files:
        path = Path(name)
        if not path.is_file():
            raise PshError(f'{name} does not exist.')
        (sources if path.suffix in ('.cpp', '.cc') else inputs).append(path)
    if not sources:
        sources = [Path('main.cpp')]
        if not sources[0].is_file():
            sources = sorted(Path().glob('*.cpp'))
            if not sources:
                raise PshError('There is no .cpp file here.')
            if len(sources) > 1:
                names = ' '.join(path.name for path in sources)
                raise PshError(f'There is no main.cpp. Name what to compile, for example: psh run {names}')
    if args.interactive:
        inputs = []
    elif not inputs:
        inputs = samples.find_inputs(sources[0].parent)

    program = runner.compile_solution(sources, args.check, lambda message: print(message, file=sys.stderr))
    if program is None:
        return 2
    if not inputs:
        print(color('Reading from the terminal, without limits.', 2))
        code = subprocess.run([str(program.resolve())]).returncode
        return 0 if code == 0 else 1

    passed = failed = 0
    for path in inputs:
        result = runner.execute(program, path, args.time, args.memory * 2**20, args.check)
        answer = samples.answer_for(path)
        # Linux counts psh's own memory at the moment it starts the program,
        # so small values are not the program's.
        megabytes = result.memory / 2**20
        facts = f'{result.seconds * 1000:.0f} ms, ' + (f'{megabytes:.0f} MB' if megabytes >= 32 else '< 32 MB')
        if path.stat().st_size == 0:
            facts += ', the input is empty'
        difference = None
        if result.status != 'ok':
            labels = {'time': 'TIME LIMIT', 'output': 'OUTPUT LIMIT', 'crash': 'CRASH'}
            label, shade = f'{labels[result.status]} ({result.detail})', 31
        elif answer is None:
            label, shade = 'no answer file', 33
        else:
            difference = samples.first_difference(answer.read_text(errors='replace'),
                                                  result.output.decode('utf-8', 'replace'), args.eps)
            label, shade = ('WRONG', 31) if difference else ('OK', 32)
        failed += shade == 31
        passed += shade == 32
        print(f'{color("== " + path.name, 1)}  {color(label, shade)}  {color(facts, 2)}')
        if label != 'OK':
            if difference:
                print(difference)
                show('expected:', answer.read_bytes())
                show('output:', result.output)
            elif result.output:
                show(None, result.output)
        if result.errors:
            show('stderr:', result.errors)
        if result.status == 'crash' and not args.check:
            print(color('Try psh run -g to see where it goes wrong.', 2))
    if passed + failed > 1:
        print(f'{passed} OK, {failed} failed')
    return 1 if failed else 0


def command_login(args):
    try:
        email = input('Email: ').strip()
        password = getpass.getpass('Password: ')
    except EOFError:
        raise PshError('psh login needs a terminal to ask for your password.') from None
    account.login(args.site, email, password)
    print(f'Signed in as {email}')
    return 0


def command_push(args):
    folder, link, problems = push.linked_folders(Path.cwd())
    state = account.call('/user/state')
    contest = practice = None
    if link:
        contest = push.find(state['catalog']['contests'], link, 'contest')
        practice = push.practice_for(state, contest, folder)
        print(color(contest['title'], 1))
    template = folders.find_template(folder).read_text(errors='replace')
    failed = 0
    for path in problems:
        label = None
        try:
            problem, label, member = push.problem_for(state, contest, path)
            files = push.read_solution(path, template)
            if files is None:
                result, shade = 'skipped, nothing written yet', 2
            else:
                body = {'problemId': problem, 'files': files}
                if member:
                    body |= {'contestId': contest['id'], 'practiceId': practice}
                saved = account.call('/user/solution', body)
                version = f'version {saved["version"]}'
                result, shade = (f'saved, {version}', 32) if saved['created'] else (f'no changes, {version}', 2)
        except PshError as error:
            # Only a refusal of this one problem lets the others continue.
            if isinstance(error, account.ApiError) and error.status not in (400, 413):
                raise
            result, shade = f'not saved: {error}', 31
            failed += 1
        print(f'  {path.name} → {label or "?"}  {color(result, shade)}')
    return 1 if failed else 0


def positive(kind):
    def parse(text):
        value = kind(text)
        if not 0 < value < 10**6:
            raise ValueError
        return value
    parse.__name__ = 'positive number'
    return parse


def build_parser():
    parser = argparse.ArgumentParser(prog='psh', description='Set up and test problem solving folders.')
    commands = parser.add_subparsers(required=True, metavar='command')

    new = commands.add_parser('new', help='start a new contest folder')
    new.add_argument('problems', nargs='+', help='how many problems, or their labels: 13, or A B C1')
    new.add_argument('-n', '--name', help='contest folder name (default: today, as YYYYMMDD, then YYYYMMDD-2)')
    new.set_defaults(run=command_new)

    add = commands.add_parser('add', help='add problems to the contest you are in')
    add.add_argument('problems', nargs='+', help='problem labels: D, or D E F1')
    add.set_defaults(run=command_add)

    run = commands.add_parser('run', help='compile main.cpp and run every input here')
    run.add_argument('files', nargs='*', help='other sources (.cpp) or only these inputs')
    run.add_argument('-g', '--check', action='store_true', help='find bad memory access, overflow and bad indexes')
    run.add_argument('-i', '--interactive', action='store_true', help='type the input yourself')
    run.add_argument('-t', '--time', type=positive(float), default=10, metavar='S', help='time limit (default: 10 s)')
    run.add_argument('-m', '--memory', type=positive(int), default=2048, metavar='MB', help='memory limit (default: 2048 MB)')
    run.add_argument('-e', '--eps', type=positive(float), metavar='X', help='accept numbers this close, such as 1e-6')
    run.set_defaults(run=command_run)

    login = commands.add_parser('login', help='sign in to ps-checklist')
    login.add_argument('--site', default=account.SITE, metavar='URL', help='another ps-checklist site')
    login.set_defaults(run=command_login)

    save = commands.add_parser('push', help='save your solutions to ps-checklist')
    save.set_defaults(run=command_push)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.run(args)
    except PshError as error:
        print(f'psh: {error}', file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == '__main__':
    sys.exit(main())
