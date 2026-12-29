"""The psh command."""

import argparse
import getpass
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

from . import PshError, account, folders, link, push, runner, samples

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


def ask(question, default='y'):
    while True:
        try:
            reply = input(f'{question} {"[Y/n]" if default == "y" else "[y/N]"} ').strip().lower() or default
        except EOFError:
            raise PshError('psh needs a terminal to ask you this.') from None
        if reply in ('y', 'yes', 'n', 'no'):
            return reply[0] == 'y'


def choose(contests, notes):
    for number, (contest, note) in enumerate(zip(contests, notes), 1):
        print(f'  {number:2}  {note:10}  {contest["title"]}')
    try:
        reply = input(f'Which one? [1-{len(contests)}, Enter for none] ').strip()
    except EOFError:
        raise PshError('psh needs a terminal to ask you this.') from None
    if not reply:
        return None
    if not (reply.isascii() and reply.isdecimal() and 1 <= int(reply) <= len(contests)):
        raise PshError(f'{reply} is not one of the numbers.')
    return contests[int(reply) - 1]


def is_same(contest, shared):
    print(f'ps-checklist has a contest with {shared} of the same problems:')
    print(f'  {color(contest["title"], 1)}')
    return ask('Is it this one?')


def command_new(args):
    if any(link.is_link(problem) for problem in args.problems):
        if len(args.problems) > 1:
            raise PshError('Give one contest link, or problem labels, not both.')
        return new_linked(args.problems[0], args.name)
    names = folders.folder_names(args.problems)
    folder = folders.new_contest_folder(args.name)
    folders.add_problems(folder, names)
    print(f'Created {" ".join(names)} in {folder}')
    print(f'cd {folder}')
    return 0


def new_linked(target, name):
    """Start a contest from its link. Without the problem list, make 13 folders and keep the link."""
    kind = link.link_kind(target)
    if kind == 'problem':
        raise PshError('That is a problem link. Use the link of its contest.')
    state = contest = reason = None
    try:
        state = account.call('/user/state')
        contest = link.contest_for(state, target, is_same)
        if not contest['problems']:
            raise link.NotYet('ps-checklist has no problem list for this contest.')
    except PshError as error:
        # A wrong link would only make a useless folder.
        if kind is None or isinstance(error, link.BadLink):
            raise
        contest, reason = None, error
    names, left_out = folders.folder_names(['13']), []
    saved = link.address(target, 'contest')
    if contest:
        labels = [str(member['index']) for member in contest['problems']]
        left_out = [label for label in labels if '/' in label or label.startswith('.')]
        names = [folders.folder_name(label) for label in labels if label not in left_out]
        saved = link.link_of(contest, state['catalog']['contests'], 'contest')
    folder = folders.new_contest_folder(name)
    folders.add_problems(folder, names)
    folders.write_setting(folder, 'contest', saved)
    if contest:
        print(color(contest['title'], 1))
    print(f'Created {" ".join(names)} in {folder}')
    if left_out:
        print(f'No folder for: {" ".join(left_out)}')
    if contest:
        try:
            day = folder_day(folder) or datetime.combine(date.today(), datetime.min.time())
            record = link.practice_near(state, contest, day) or create_practice(contest, day)
            print(f'Practice record: {record["date"]}')
        except PshError as error:
            reason = error
    if reason:
        print(color(f'Not linked yet: {reason}', 33))
        print('Its link is saved. Later, run psh link in the folder to finish.')
    print(f'cd {folder}')
    return 1 if reason else 0


def folder_day(folder):
    return datetime.strptime(folder.name[:8], '%Y%m%d') if folders.is_dated(folder.name) else None


def create_practice(contest, day):
    return account.call('/user/practice', {'contestId': contest['id'], 'date': f'{day:%Y-%m-%d}'})


def command_link(args):
    text = ' '.join(args.what).strip()
    here = Path.cwd()
    if link.is_link(text) and link.link_kind(text) == 'problem':
        if folders.is_contest(here):
            raise PshError("That is a problem link. Go into the problem's folder first.")
        if not folders.is_problem(here):
            raise PshError('This is not a problem folder: it has no .cpp file and is not in a contest folder.')
        return link_problem(here, text)
    return link_contest(folders.current_contest(), text)


def keep_link(folder, kind, target, reason):
    """Save a link that ps-checklist cannot resolve yet."""
    old = folders.read_settings(folder).get(kind)
    new = link.address(target, kind)
    print(color(f'Not linked yet: {reason}', 33))
    if old and link.link_key(old, kind) != link.link_key(new, kind) and not ask(f'Replace the link {old}?', 'n'):
        return 1
    folders.write_setting(folder, kind, new)
    print(f'Its link is saved in {folder / "psh.toml"}.')
    print('Later, run psh link again to finish.' if kind == 'contest' else 'psh push will work once it is there.')
    return 1


def link_problem(folder, target):
    old = folders.read_settings(folder).get('problem')
    state = account.call('/user/state')
    problems = state['catalog']['problems']
    try:
        problem = link.problem_for(state, target, is_same)
    except link.NotYet as error:
        return keep_link(folder, 'problem', target, error)
    print(f'  {folder.name}  {problem["title"]}')
    if old and link.matches(problem, old, 'problem'):
        print('Already linked.')
        return 0
    if not (ask(f'Replace the link {old}?', 'n') if old else ask('Link?')):
        print('Nothing was linked.')
        return 1
    folders.write_setting(folder, 'problem', link.link_of(problem, problems, 'problem'))
    print(color('Linked.', 32))
    return 0


def find_contest(state, folder, text):
    """The contest for the words given to psh link, or for the folder's date."""
    contests = state['catalog']['contests']
    if text:
        found = link.search(contests, text)
        if not found:
            raise PshError(f'No contest in ps-checklist has "{text}" in its title. Give its link to add it.')
        if len(found) > 20:
            print(f'{len(found)} contests match; these are the newest 20. More words narrow it down.')
        return choose(found[:20], [str(contest.get('year') or '') for contest in found[:20]])
    day = folder_day(folder)
    dates = {record['contestId']: record['date'] for record in state['practiceRecords']
             if day and abs((datetime.strptime(record['date'], '%Y-%m-%d') - day).days) <= 1}
    found = [contest for contest in contests if contest['id'] in dates]
    if not found:
        raise PshError('No practice record has the date of this folder. Give the contest link, or words from its title.')
    print(f'Practice records around the date of {folder.name}:')
    return choose(found, [dates[contest['id']] for contest in found])


def show_folders(folder, contest, titles):
    """Print which problem each folder is."""
    members = {folders.folder_name(str(member['index'])).upper(): member for member in contest['problems'] or []}
    seen = set()
    for path in sorted(path for path in folder.iterdir() if path.is_dir() and not path.name.startswith('.')):
        member = members.get(path.name.upper())
        if 'problem' in folders.read_settings(path):
            print(f'  {path.name}  has its own link')
        elif member:
            print(f'  {path.name}  {member["index"]}  {titles.get(member["problemId"], "")}')
        else:
            print(color(f'  {path.name}  no such problem, left alone', 33))
        seen.add(path.name.upper())
    if missing := [str(member['index']) for name, member in members.items() if name not in seen]:
        print(f'  No folder: {" ".join(missing)}')


def link_contest(folder, text):
    old = folders.read_settings(folder).get('contest')
    state = account.call('/user/state')
    contests = state['catalog']['contests']
    target = text if link.is_link(text) else old if not text else None
    if target:
        try:
            contest = link.contest_for(state, target, is_same)
        except link.NotYet as error:
            return keep_link(folder, 'contest', target, error)
    else:
        contest = find_contest(state, folder, text)
        if contest is None:
            print('Nothing was linked.')
            return 1
    print(f'{color(contest["title"], 1)} ({len(contest["problems"] or [])} problems)')
    print(f'Folder: {folder}')
    show_folders(folder, contest, {problem['id']: problem['title'] for problem in state['catalog']['problems']})

    same = bool(old) and link.matches(contest, old, 'contest')
    day = folder_day(folder)
    record = link.practice_near(state, contest, day) if day else None
    if same and not day:
        record = next((record for record in state['practiceRecords'] if record['contestId'] == contest['id']), None)
    if same and record:
        print(f'Already linked. Practice record: {record["date"]}')
        return 0
    if not day:
        day = ask_date()
        record = link.practice_near(state, contest, day)
    print(f'Practice record: {record["date"] if record else f"new, {day:%Y-%m-%d}"}')
    if not (ask(f'Replace the link {old}?', 'n') if old and not same else ask('Link?')):
        print('Nothing was linked.')
        return 1
    if record is None:
        create_practice(contest, day)
    folders.write_setting(folder, 'contest', link.link_of(contest, contests, 'contest'))
    print(color('Linked.', 32))
    return 0


def ask_date():
    today = f'{date.today():%Y-%m-%d}'
    try:
        text = input(f'Which day did you do it? [{today}] ').strip() or today
    except EOFError:
        raise PshError('psh needs a terminal to ask you this.') from None
    try:
        return datetime.strptime(text, '%Y-%m-%d')
    except ValueError:
        raise PshError(f'{text} is not a date such as {today}.') from None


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
    folder, contest_link, problems = push.linked_folders(Path.cwd())
    state = account.call('/user/state')
    contest = practice = None
    if contest_link:
        contest = link.find(state['catalog']['contests'], contest_link, 'contest')
        day = folder_day(folder)
        practice = (link.practice_near(state, contest, day) or {}).get('id') if day else None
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
    new.add_argument('problems', nargs='+', help='how many problems, their labels, or the contest link: 13, or A B C1')
    new.add_argument('-n', '--name', help='contest folder name (default: today, as YYYYMMDD, then YYYYMMDD-2)')
    new.set_defaults(run=command_new)

    add = commands.add_parser('add', help='add problems to the contest you are in')
    add.add_argument('problems', nargs='+', help='problem labels: D, or D E F1')
    add.set_defaults(run=command_add)

    connect = commands.add_parser('link', help='tell which ps-checklist contest or problem this folder is')
    connect.add_argument('what', nargs='*', help='its link, or words from the contest title '
                         '(default: your practice records of this day)')
    connect.set_defaults(run=command_link)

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
