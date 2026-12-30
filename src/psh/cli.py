"""The psh command."""

import argparse
import getpass
import sys
from datetime import date, datetime
from pathlib import Path

from . import PshError, account, fetch, folders, link, push, report, runner, samples, sources
from .report import color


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
        try:
            fetch_problems(state, contest, sorted(folder / name for name in names), folders.find_template(folder))
        except PshError as error:
            print(color(f'No samples: {error}', 33))
            print('Later, run psh fetch in the folder.')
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


def forget_contest(folder, old, new, state):
    """Before linking to another contest, forget which problems of the old one the folders were."""
    if not old or link.link_key(old, 'contest') == link.link_key(new, 'contest'):
        return
    contest = link.lookup(state['catalog']['contests'], old, 'contest')
    members = {member['problemId'] for member in (contest or {}).get('problems') or []}
    changed = []
    for path in sorted(path for path in folder.iterdir() if path.is_dir()):
        if address := folders.read_settings(path).get('problem'):
            problem = link.lookup(state['catalog']['problems'], address, 'problem')
            if problem and problem['id'] in members:
                folders.forget_problem(path)
                changed.append(path.name)
    if changed:
        print(f'Removed what psh.toml said about the old problems: {" ".join(changed)}. Run psh fetch for the new ones.')


def keep_link(folder, kind, target, reason, state):
    """Save a link that ps-checklist cannot resolve yet."""
    old = folders.read_settings(folder).get(kind)
    new = link.address(target, kind)
    print(color(f'Not linked yet: {reason}', 33))
    if old and link.link_key(old, kind) != link.link_key(new, kind) and not ask(f'Replace the link {old}?', 'n'):
        return 1
    if kind == 'contest':
        forget_contest(folder, old, new, state)
    elif old and link.link_key(old, kind) != link.link_key(new, kind):
        folders.forget_problem(folder)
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
        return keep_link(folder, 'problem', target, error, state)
    print(f'  {folder.name}  {problem["title"]}')
    if old and link.matches(problem, old, 'problem'):
        print('Already linked.')
        return 0
    if not (ask(f'Replace the link {old}?', 'n') if old else ask('Link?')):
        print('Nothing was linked.')
        return 1
    if old:
        folders.forget_problem(folder)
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


def show_folders(folder, contest, problems):
    """Print which problem each folder is."""
    members = {folders.folder_name(str(member['index'])).upper(): member for member in contest['problems'] or []}
    titles = {problem['id']: problem['title'] for problem in problems}
    seen = set()
    for path in sorted(path for path in folder.iterdir() if path.is_dir() and not path.name.startswith('.')):
        member = members.get(path.name.upper())
        # psh fetch writes the link of the same problem, which needs no mention.
        own = folders.read_settings(path).get('problem')
        found = link.lookup(problems, own, 'problem') if own else None
        if own and not (member and found and found['id'] == member['problemId']):
            print(f'  {path.name}  has its own link' + (f': {found["title"]}' if found else ''))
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
            return keep_link(folder, 'contest', target, error, state)
    else:
        contest = find_contest(state, folder, text)
        if contest is None:
            print('Nothing was linked.')
            return 1
    print(f'{color(contest["title"], 1)} ({len(contest["problems"] or [])} problems)')
    print(f'Folder: {folder}')
    show_folders(folder, contest, state['catalog']['problems'])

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
    new = link.link_of(contest, contests, 'contest')
    if not same:
        forget_contest(folder, old, new, state)
    folders.write_setting(folder, 'contest', new)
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
    paths = [Path(name) for name in args.files]
    if missing := [str(path) for path in paths if not path.is_file()]:
        raise PshError(f'{missing[0]} does not exist.')
    chosen = [path for path in paths if path.suffix in ('.cpp', '.cc')]
    named = [path for path in paths if path not in chosen]
    solution = chosen or default_sources()
    files = sources.with_grader(solution)

    problem = folders.read_settings(files[0].parent)
    kind = problem.get('type')
    has_grader = len(files) > len(solution) or any(path.stem.lower() in push.GRADERS for path in files)
    if len(files) > 1:
        print(color(f'Compiling {" ".join(path.name for path in files)}', 2))
    if kind == 'communication' and not has_grader:
        raise PshError('This problem runs two programs that talk to each other. psh needs its grader.cpp for that.')
    if kind == 'grader' and not has_grader and not any(sources.has_main(path) for path in files):
        raise PshError('This problem needs its grader. Put grader.cpp and its header here, or try psh fetch.')
    by_hand = args.interactive or kind == 'interactive' and not has_grader and not named
    if by_hand and not args.interactive:
        print(color('Interactive problem: answer as the judge would.', 2))
    inputs = [] if by_hand else named or samples.find_inputs(files[0].parent)
    if not named and len(inputs) > 1:
        # psh new makes an empty 1.in. Something must still run if all are empty.
        filled = [path for path in inputs if not samples.is_empty(path)] or inputs[:1]
        if skipped := [path.name for path in inputs if path not in filled]:
            print(color(f'Skipped, empty: {" ".join(skipped)}', 2))
        inputs = filled

    def compile_program(checked):
        return runner.compile_solution(files, checked, lambda message: print(message, file=sys.stderr))

    program = compile_program(args.check)
    if program is None:
        template = folders.find_template(files[0].resolve().parent.parent).read_text(errors='replace')
        if all(push.is_untouched(path, template) for path in files):
            print(f'{files[0]} is still the template: nothing is written yet.', file=sys.stderr)
        return 2
    config = folders.load_config()
    args.time = args.time or config.get('time', folders.LIMITS['time'])
    args.memory = args.memory or int(config.get('memory', folders.LIMITS['memory'])) or 1
    if not inputs:
        print(color('Reading from the terminal, without limits.', 2))
        return 0 if runner.execute_by_hand(program, args.memory * 2**20) == 0 else 1
    return report.run_inputs(program, inputs, args, sources.fixed_names(files),
                             lambda: compile_program(True), problem)


def default_sources():
    here = Path()
    try:
        names = push.solution_names(here)
    except push.SeveralFiles:
        found = [name for name in push.sources(here) if Path(name).stem.lower() not in push.GRADERS]
        raise PshError(f'There is no main.cpp, only {" ".join(found)}. '
                       f'Name what to compile, for example: psh run {found[0]}') from None
    if not names:
        raise PshError('There is no .cpp file here.')
    if missing := [name for name in names if not Path(name).is_file()]:
        raise PshError(f'{missing[0]}, named in psh.toml, does not exist.')
    return [Path(name) for name in names]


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


def command_fetch(args):
    folder, contest_link, problems = push.linked_folders(Path.cwd())
    state = account.call('/user/state')
    contest = link.find(state['catalog']['contests'], contest_link, 'contest') if contest_link else None
    if contest:
        print(color(contest['title'], 1))
    return fetch_problems(state, contest, problems, folders.find_template(folder))


def fetch_problems(state, contest, paths, template):
    """Write what ps-checklist has for each folder. Return 1 if any has nothing to test with."""
    template = template.read_text(errors='replace')
    problems, wrong = {}, {}
    for path in paths:
        try:
            problems[path] = push.problem_for(state, contest, path)[:2]
        except PshError as error:
            wrong[path] = error
    stored = fetch.stored(list(dict.fromkeys(problem for problem, _ in problems.values()))) if problems else {}
    entries = {problem['id']: problem for problem in state['catalog']['problems']}
    offline, failed = None, 0
    for path in paths:
        problem, label = problems.get(path, (None, '?'))
        reason, words = wrong.get(path), ''
        if problem:
            parts = stored.get(problem, {})
            try:
                if not fetch.is_enough(parts):
                    if offline:
                        raise offline
                    parts = fetch.from_judge(problem)
            except PshError as error:
                # The folder can still get its type or grader. A refused session ends everything.
                if isinstance(error, account.ApiError) and error.status in (401, 429):
                    raise
                offline = error if isinstance(error, fetch.Offline) else offline
                reason = error
            try:
                entry = entries[problem]
                words = fetch.write_all(path, entry['title'], link.link_of(entry, entries.values(), 'problem'), parts, template)
            except (PshError, OSError) as error:
                reason = error
        print(f'  {path.name} → {label}  {color(words, 32)}{"; " if words and reason else ""}'
              + (color(f'no samples: {reason}' if problem else str(reason), 33) if reason else ''))
        if reason:
            failed += 1
            if address := next((value for value in entries.get(problem, {}).get('link', {}).values() if value), None):
                print(f'       {address}')
    return 1 if failed else 0


def command_help(args):
    parser = build_parser()
    if not args.command:
        print(OVERVIEW)
        return 0
    # argparse prints the help of a command, or an error with the known commands.
    parser.parse_args([args.command, '--help'])


def command_config(args):
    if args.key is None:
        return show_config()
    if not args.value:
        raise PshError(f'Give a value too, for example: psh config {args.key} {CONFIG[args.key]}')
    text = ' '.join(args.value)
    if text == 'default':
        value = None
    elif args.key == 'practice':
        path = Path(text).expanduser().resolve()
        if not path.is_dir():
            raise PshError(f'The folder {path} does not exist.')
        value = str(path)
    else:
        try:
            value = positive(int if args.key == 'memory' else float)(text)
        except ValueError:
            raise PshError(f'{args.key} must be a positive number, such as {CONFIG[args.key]}.') from None
        value = int(value) if value == int(value) else value
    folders.write_config(args.key, value)
    return show_config()


def show_config():
    config = folders.load_config()
    rows = [('practice', config.get('practice') or 'where you are', 'contest folders go here')]
    rows += [(key, f'{config.get(key, usual):g} {unit}', f'limit of psh run, or {flag} for one run')
             for (key, usual), unit, flag in zip(folders.LIMITS.items(), ('s', 'MB'), ('-t', '-m'))]
    width = max(len(value) for _, value, _ in rows)
    for key, value, meaning in rows:
        note = '' if key in config else ' (default)'
        print(f'  {key:9} {value:{width}}  {color(meaning + note, 2)}')
    template = folders.find_template(folders.config_dir())
    print(f'\n  template  {template}')
    try:
        print(f'  account   {account.read_session()["email"]}')
    except PshError as error:
        print(f'  account   {error}')
    print(f'\nSaved in {folders.config_path()}. To change one: psh config time 5, or psh config time default')
    return 0


def positive(kind):
    def parse(text):
        value = kind(text)
        if not 0 < value < 10**6:
            raise ValueError
        return value
    parse.__name__ = 'positive number'
    return parse


CONFIG = {'practice': '~/practice', 'time': '5', 'memory': '512'}
OVERVIEW = """\
psh sets up contest folders, tests your solutions and saves them to ps-checklist.

Start
  psh new LINK      today's folder for a contest, with its samples
  psh new 13        without a link: AA to MM, still empty. Or name them: psh new A B C1
  psh add D         one more problem

Solve, in a problem folder
  psh run           compile, run every sample and compare
  psh run 2.in      only this input
  psh run -g        find bad memory access, overflow and bad indexes
  psh run -i        type the input yourself

ps-checklist
  psh link LINK     tell which contest or problem a folder is
  psh fetch         get samples, graders and problem details
  psh push          save your solutions

Setup
  psh login         sign in to ps-checklist
  psh config        see or change your settings

psh help COMMAND shows every option of a command."""


def build_parser():
    parser = argparse.ArgumentParser(prog='psh', description='Set up and test problem solving folders.')
    commands = parser.add_subparsers(metavar='command')
    parser.set_defaults(run=command_help, command=None)

    explain = commands.add_parser('help', help='show what psh can do, or the options of a command')
    explain.add_argument('command', nargs='?', help='such as run')
    explain.set_defaults(run=command_help)

    settings = commands.add_parser('config', help='see or change your settings')
    settings.add_argument('key', nargs='?', choices=CONFIG, help='which setting')
    settings.add_argument('value', nargs='*', default=None, help='its new value, or default to remove it')
    settings.set_defaults(run=command_config)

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
    run.add_argument('-t', '--time', type=positive(float), metavar='S', help='time limit (default: 10 s, or time in config.toml)')
    run.add_argument('-m', '--memory', type=positive(int), metavar='MB', help='memory limit (default: 1024 MB, or memory in config.toml)')
    run.add_argument('-e', '--eps', type=positive(float), metavar='X', help='how close decimals must be (default: 1e-6)')
    run.set_defaults(run=command_run)

    get = commands.add_parser('fetch', help='get samples, graders and problem types from ps-checklist')
    get.set_defaults(run=command_fetch)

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
