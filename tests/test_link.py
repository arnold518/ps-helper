import re
from datetime import date

import pytest

from psh import PshError, account, cli, folders, link
from test_push import GYM, home, signed_in, site, write  # noqa: F401

NEW = 'https://codeforces.com/contest/2050'
JOB = '0' * 32


def round_data(url, names):
    return {'source': 'cf', 'url': url, 'name': 'New Round', 'problemCount': len(names), 'problems': [
        {'name': name, 'index': chr(65 + n), 'url': f'{url}/problem/{chr(65 + n)}'} for n, name in enumerate(names)]}


@pytest.fixture
def judge(signed_in, monkeypatch):
    """Add the fetch, import and practice calls to the test site."""
    monkeypatch.setattr(link.time, 'sleep', lambda seconds: None)
    signed_in.fetched = round_data(NEW, ['One', 'Two'])
    signed_in.waits, signed_in.offline, signed_in.failure = 1, False, None
    before = signed_in.answer

    def answer(path, body, headers):
        ok = {'ok': True}
        if path.startswith('/api/enqueue/'):
            signed_in.enqueued = path, body
            return 202, ok | {'job': {'jobId': JOB, 'status': 'QUEUED'}}
        if path == f'/api/job/result?id={JOB}':
            if signed_in.offline:
                return 202, ok | {'job': {'jobId': JOB, 'message': 'The crawler is offline.'}}
            if signed_in.failure:
                return signed_in.failure, {'ok': False, 'error': {'message': 'judge said no'}}
            signed_in.waits -= 1
            return (202, ok | {'job': {'jobId': JOB}}) if signed_in.waits >= 0 else (200, ok | {'data': signed_in.fetched})
        if path == '/api/user/import':
            assert body == {'source': 'cf', 'jobId': JOB}
            url = signed_in.fetched['url']
            problems = [{'id': f'n{n}', 'title': item['name'], 'link': {'cf': item['url'], 'qoj': None}}
                        for n, item in enumerate(signed_in.fetched['problems'])]
            contest = {'id': 'new', 'title': signed_in.fetched['name'], 'year': '2026',
                       'link': {'cf': url, 'standings': url + '/standings'},
                       'problems': [{'index': chr(65 + n), 'problemId': f'n{n}'} for n in range(len(problems))]}
            signed_in.state['catalog']['contests'].append(contest)
            signed_in.state['catalog']['problems'] += problems
            return 200, ok | {'data': {'contest': contest, 'problems': problems}}
        if path == '/api/user/practice':
            record = {'id': f'r{len(signed_in.state["practiceRecords"])}', **body}
            signed_in.state['practiceRecords'].append(record)
            return 200, ok | {'data': record}
        return before(path, body, headers)

    monkeypatch.setattr(signed_in, 'answer', answer)
    return signed_in


@pytest.fixture
def replies(monkeypatch):
    """Answers to type. A question without one fails like a missing terminal."""
    waiting = []

    def reply(prompt):
        print(prompt)
        if not waiting:
            raise EOFError
        return waiting.pop(0)
    monkeypatch.setattr('builtins.input', reply)
    return waiting


def used(site, path):
    return [body for called, body, _ in site.calls if called == '/api' + path]


def setting(folder):
    return folders.read_settings(folder)


# --- which folder this is

def test_folder_kinds(tmp_path):
    def make(path, *files):
        folder = tmp_path / 'root' / path
        folder.mkdir(parents=True)
        for name in files:
            write(folder / name.rpartition('/')[0], **{})
            (folder / name).write_text('contest = "x"' if name.endswith('toml') else '')
        return 'contest' if folders.is_contest(folder) else 'problem' if folders.is_problem(folder) else None

    assert make('20261229') == make('20261229-mock') == 'contest'
    assert make('20261229/AA') == 'problem'
    assert make('20261229/BB', 'main.cpp', 'brute/main.cpp') == 'problem'
    assert make('linked', 'psh.toml') == 'contest'
    assert make('linked/AA') == 'problem'
    assert make('mock-3', 'AA/main.cpp', 'BB/main.cpp') == 'contest'
    assert make('mock-3/CC', 'main.cpp', 'brute/main.cpp') == 'problem'
    assert make('castle', 'castle.cpp') == 'problem'
    assert make('notes', 'plan.txt') is None


def test_add_inside_a_problem_with_a_subfolder(home, monkeypatch):
    write(home / 'AA', main_cpp='x')
    write(home / 'AA/brute', main_cpp='x')
    monkeypatch.chdir(home / 'AA')
    assert cli.main(['add', 'B']) == 0
    assert (home / 'BB/main.cpp').exists() and not (home / 'AA/BB').exists()


@pytest.mark.parametrize('address, kind', [
    (GYM, 'contest'), (GYM + '/standings', 'contest'), (GYM + '/problem/a', 'problem'),
    ('codeforces.com/problemset/problem/954/G', 'problem'), ('https://atcoder.jp/contests/abc380/tasks', 'contest'),
    ('https://atcoder.jp/contests/abc380/tasks/abc380_a', 'problem'), ('https://qoj.ac/contest/9/problem/4', 'problem'),
    ('https://qoj.ac/contest/9', 'contest'), ('https://oj.uz/problem/view/IOI22_fish', 'problem'),
    ('https://doj.kr/ko/contests/dc9', 'contest'), ('https://codeforces.com/group/x/contest/1', None),
    ('https://example.com/contest/1', None),
])
def test_link_kinds(address, kind):
    assert link.is_link(address)
    assert link.link_kind(address) == kind


def test_words_are_not_links():
    assert not any(map(link.is_link, ('', 'Latin America 2025', 'No. 5', 'Day 1/2')))


# --- psh.toml

def test_a_setting_keeps_the_rest_of_the_file(tmp_path):
    path = tmp_path / 'psh.toml'
    path.write_text('# mine\nsolution = ["a.cpp"]\n')
    folders.write_setting(tmp_path, 'problem', 'https://x/1')
    folders.write_setting(tmp_path, 'problem', 'https://x/2')
    assert path.read_text() == 'problem = "https://x/2"\n# mine\nsolution = ["a.cpp"]\n'
    assert not list(tmp_path.glob('.psh*'))


@pytest.mark.parametrize('text, value', [('[x]\nproblem = "y"\n', 'z'), ('problem = """\nq"""\n', 'z')])
def test_a_file_that_cannot_be_changed_safely_is_left_alone(tmp_path, text, value):
    (tmp_path / 'psh.toml').write_text(text)
    with pytest.raises(PshError, match='safely'):
        folders.write_setting(tmp_path, 'problem', value)
    assert (tmp_path / 'psh.toml').read_text() == text


def test_a_setting_can_be_removed(tmp_path):
    path = tmp_path / 'psh.toml'
    path.write_text('title = "a"\n# mine\ntype = "batch"\ntime = 1.0')
    folders.write_setting(tmp_path, 'type', None)
    folders.write_setting(tmp_path, 'time', None)
    assert path.read_text() == 'title = "a"\n# mine\n'


# --- psh link, contests

def test_link_a_known_contest(judge, home, replies, capsys):
    write(home / 'AA', main_cpp='a')
    write(home / 'c1', main_cpp='a')
    write(home / 'XX', main_cpp='a')
    judge.state['practiceRecords'].clear()
    replies.append('')
    assert cli.main(['link', GYM + '/standings']) == 0
    out = capsys.readouterr().out
    assert 'AA  A  Task 1' in out and 'c1  C1  Task 3' in out and 'XX  no such problem' in out
    assert 'No folder: B' in out and 'new, 2026-12-28' in out
    assert setting(home) == {'contest': GYM}
    assert used(judge, '/user/practice') == [{'contestId': 'c1', 'date': '2026-12-28'}]
    # A second time there is nothing to ask or change.
    assert cli.main(['link', GYM]) == cli.main(['link']) == 0
    assert 'Already linked' in capsys.readouterr().out
    assert len(used(judge, '/user/practice')) == 1
    assert cli.main(['push']) == 1  # XX has no problem
    assert set(judge.saved) == {'p1', 'p3'}


def test_a_record_a_day_away_is_used(judge, home, replies, capsys):
    replies.append('y')
    assert cli.main(['link', GYM]) == 0
    assert 'Practice record: 2026-12-27' in capsys.readouterr().out
    assert not used(judge, '/user/practice')


def test_no_changes_nothing(judge, home, replies):
    judge.state['practiceRecords'].clear()
    replies.append('n')
    assert cli.main(['link', GYM]) == 1
    assert setting(home) == {} and not used(judge, '/user/practice')


def test_from_a_problem_folder_a_contest_link_is_for_the_contest(judge, home, replies, monkeypatch):
    write(home / 'AA', main_cpp='a')
    monkeypatch.chdir(home / 'AA')
    replies.append('y')
    assert cli.main(['link', GYM]) == 0
    assert setting(home) == {'contest': GYM} and setting(home / 'AA') == {}


def test_link_imports_a_missing_contest(judge, home, replies, capsys):
    write(home / 'AA', main_cpp='a')
    replies.append('y')
    assert cli.main(['link', NEW]) == 0
    assert judge.enqueued == ('/api/enqueue/fetch/cf/contest', {'url': NEW})
    assert 'AA  A  One' in capsys.readouterr().out
    assert setting(home) == {'contest': NEW}
    assert used(judge, '/user/practice') == [{'contestId': 'new', 'date': '2026-12-28'}]


@pytest.mark.parametrize('answer', ['y', 'n'])
def test_the_same_contest_from_another_judge(judge, home, replies, capsys, answer):
    contest = judge.state['catalog']['contests'][0]
    contest['link'] = {'cf': None, 'qoj': 'https://qoj.ac/contest/7'}
    judge.fetched = round_data(GYM, ['task 1', 'Task-2', 'Other'])
    replies += [answer, 'y']
    assert cli.main(['link', GYM]) == 0
    assert '2 of the same problems' in capsys.readouterr().out
    assert setting(home) == {'contest': 'https://qoj.ac/contest/7' if answer == 'y' else GYM}
    assert len(used(judge, '/user/import')) == (answer == 'n')


def test_two_rounds_of_one_judge_are_not_the_same(judge):
    contest = judge.state['catalog']['contests'][0]
    data = round_data(NEW, ['Task 1', 'Task 2', 'Task 3'])
    contest['link'] = {'cf': 'https://codeforces.com/contest/2049'}
    assert link.same_contests(judge.state, 'cf', data) == []
    contest['link'] = {'cf': GYM}
    assert link.same_contests(judge.state, 'cf', data) == [(3, contest)]
    assert link.same_contests(judge.state, 'cf', round_data(NEW, ['Task 1', 'x', 'y'])) == []


@pytest.mark.parametrize('change, reason', [
    ({'offline': True}, 'crawler is offline'), ({'failure': 503}, 'judge said no'),
    ({'fetched': {**round_data(NEW, []), 'problems': None}}, 'not published'),
])
def test_an_import_that_must_wait_keeps_the_link(judge, home, replies, capsys, change, reason):
    vars(judge).update(change)
    assert cli.main(['link', NEW]) == 1
    assert reason in capsys.readouterr().out
    assert setting(home) == {'contest': NEW} and not used(judge, '/user/practice')
    judge.offline, judge.failure, judge.fetched = False, None, round_data(NEW, ['One', 'Two'])
    replies.append('y')
    assert cli.main(['link']) == 0
    assert used(judge, '/user/practice') == [{'contestId': 'new', 'date': '2026-12-28'}]


def test_a_slow_crawler_ends_the_wait(judge, home, monkeypatch, capsys):
    monkeypatch.setattr(link, 'WAIT', -1)
    assert cli.main(['link', NEW]) == 1
    assert 'has not answered' in capsys.readouterr().out


def test_a_contest_that_does_not_exist_changes_nothing(judge, home, capsys):
    judge.failure = 404
    assert cli.main(['link', NEW]) == 2
    assert 'judge said no' in capsys.readouterr().err
    assert setting(home) == {}


def test_a_missing_qoj_contest_keeps_the_link(judge, home, capsys):
    assert cli.main(['link', 'qoj.ac/contest/55']) == 1
    assert 'on the site' in capsys.readouterr().out
    assert setting(home) == {'contest': 'https://qoj.ac/contest/55'}


def test_replacing_a_link_asks(judge, home, replies):
    folders.write_setting(home, 'contest', 'https://qoj.ac/contest/55')
    replies.append('')
    assert cli.main(['link', GYM]) == 1
    assert setting(home) == {'contest': 'https://qoj.ac/contest/55'}
    judge.offline = True
    replies.append('')
    assert cli.main(['link', NEW]) == 1
    assert setting(home) == {'contest': 'https://qoj.ac/contest/55'}
    replies.append('y')
    assert cli.main(['link', GYM]) == 0
    assert setting(home) == {'contest': GYM}


def test_words_and_dates_find_contests(judge, home, replies, capsys):
    replies += ['1', 'y']
    assert cli.main(['link', 'america', 'latin']) == 0
    assert setting(home) == {'contest': GYM}
    assert cli.main(['link', 'nothing like this']) == 2
    (home / 'psh.toml').unlink()
    replies += ['1', 'y']
    assert cli.main(['link']) == 0
    assert setting(home) == {'contest': GYM}
    (home / 'psh.toml').unlink()
    replies.append('')
    assert cli.main(['link']) == 1
    replies.append('9')
    assert cli.main(['link']) == 2
    judge.state['practiceRecords'].clear()
    assert cli.main(['link']) == 2
    assert 'No practice record' in capsys.readouterr().err


def test_contests_that_share_their_link_use_the_id(judge, home, replies):
    contests = judge.state['catalog']['contests']
    contests[0]['link'] = {'official': 'https://example.com/2026'}
    contests.append({**contests[0], 'id': 'c2', 'title': 'Day two'})
    replies += ['1', 'y']
    assert cli.main(['link', 'latin']) == 0
    assert setting(home) == {'contest': 'c1'}
    write(home / 'AA', main_cpp='a')
    assert cli.main(['push']) == 0


def test_an_undated_folder_asks_for_the_day(judge, home, replies, monkeypatch, capsys):
    named = home.parent / 'mock'
    write(named, psh_toml='')
    write(named / 'AA', main_cpp='a')
    monkeypatch.chdir(named)
    replies += ['2026-06-01', 'y']
    assert cli.main(['link', GYM]) == 0
    assert used(judge, '/user/practice') == [{'contestId': 'c1', 'date': '2026-06-01'}]
    assert cli.main(['link', GYM]) == 0
    assert 'Already linked' in capsys.readouterr().out


# --- psh link, problems

def test_link_one_problem(judge, home, replies, monkeypatch, capsys):
    folder = home / 'castle'
    write(folder, main_cpp='a')
    monkeypatch.chdir(folder)
    replies.append('y')
    assert cli.main(['link', 'https://qoj.ac/contest/9/problem/4']) == 0
    assert setting(folder) == {'problem': f'{GYM}/problem/4'} and setting(home) == {}
    assert not used(judge, '/user/practice')
    assert cli.main(['link', 'https://qoj.ac/problem/4']) == 0
    assert 'Already linked' in capsys.readouterr().out
    assert cli.main(['push']) == 0
    assert list(judge.saved) == ['p4']


def test_a_missing_problem(judge, home, replies, monkeypatch, capsys):
    write(home / 'AA', main_cpp='a')
    monkeypatch.chdir(home / 'AA')
    replies.append('y')
    assert cli.main(['link', 'https://codeforces.com/problemset/problem/2050/b']) == 0
    assert setting(home / 'AA') == {'problem': NEW + '/problem/B'}
    assert cli.main(['link', NEW + '/problem/Z']) == 2
    replies.append('y')
    assert cli.main(['link', 'https://oj.uz/problem/view/IOI22_fish']) == 1
    assert setting(home / 'AA') == {'problem': 'https://oj.uz/problem/view/IOI22_fish'}
    assert 'Add it on the site' in capsys.readouterr().out


def test_a_problem_link_needs_a_problem_folder(judge, home, monkeypatch, capsys):
    assert cli.main(['link', GYM + '/problem/A']) == 2
    assert "Go into the problem's folder" in capsys.readouterr().err
    monkeypatch.chdir(home.parent)
    assert cli.main(['link', GYM + '/problem/A']) == 2
    assert cli.main(['link', GYM]) == 2


# --- psh new LINK

def test_new_with_a_link(judge, home, monkeypatch, capsys):
    monkeypatch.chdir(home.parent)
    assert cli.main(['new', NEW]) == 0
    folder = home.parent / f'{date.today():%Y%m%d}'
    assert sorted(path.name for path in folder.iterdir()) == ['AA', 'BB', 'psh.toml']
    assert setting(folder) == {'contest': NEW}
    assert used(judge, '/user/practice') == [{'contestId': 'new', 'date': f'{date.today()}'}]
    assert re.search(r'^cd ', capsys.readouterr().out, re.M)


def test_new_without_the_problem_list_still_makes_folders(judge, home, monkeypatch, capsys):
    judge.offline = True
    assert cli.main(['new', NEW, '-n', 'mock']) == 1
    folder = home.parent / 'mock'
    assert len(list(folder.glob('*/main.cpp'))) == 13
    assert setting(folder) == {'contest': NEW}
    assert 'crawler is offline' in capsys.readouterr().out
    account.session_path().unlink()
    assert cli.main(['new', NEW, '-n', 'other']) == 1
    assert 'not signed in' in capsys.readouterr().out


def test_new_with_a_wrong_link_makes_nothing(judge, home):
    before = sorted(home.parent.iterdir())
    judge.failure = 404
    for words in ([NEW], [NEW + '/problem/A'], ['https://example.com/x'], [NEW, 'A']):
        assert cli.main(['new', *words]) == 2
    assert sorted(home.parent.iterdir()) == before


# --- lines that psh fetch wrote

OLD = 'title = "Task 1"\nproblem = "https://codeforces.com/gym/105789/problem/1"\ntype = "batch"\ntolerance = 1e-9\n'


def test_linking_again_does_not_mention_fetched_links(judge, home, replies, capsys):
    write(home / 'AA', main_cpp='a', psh_toml=OLD)
    write(home / 'BB', main_cpp='b', psh_toml='problem = "https://qoj.ac/problem/4"\n')
    replies[:] = ['y']
    assert cli.main(['link', GYM]) == 0
    out = capsys.readouterr().out
    assert 'AA  A  Task 1' in out and 'BB  has its own link: Task 4' in out


def test_another_contest_forgets_the_old_problems(judge, home, replies, capsys):
    folders.write_setting(home, 'contest', GYM)
    write(home / 'AA', main_cpp='a', psh_toml='solution = ["a.cpp"]\n' + OLD)
    write(home / 'BB', main_cpp='b', psh_toml='problem = "https://qoj.ac/problem/4"\n')
    replies[:] = ['y']
    assert cli.main(['link', NEW]) == 0
    assert 'old problems: AA.' in capsys.readouterr().out
    assert folders.read_settings(home / 'AA') == {'solution': ['a.cpp']}
    # A link to a problem outside the old contest is the user's own.
    assert folders.read_settings(home / 'BB') == {'problem': 'https://qoj.ac/problem/4'}
    assert folders.read_settings(home)['contest'] == NEW


def test_another_problem_forgets_the_old_one(judge, home, replies, monkeypatch):
    write(home / 'AA', main_cpp='a', psh_toml=OLD)
    monkeypatch.chdir(home / 'AA')
    replies[:] = ['y']
    assert cli.main(['link', 'https://qoj.ac/problem/4']) == 0
    assert folders.read_settings(home / 'AA') == {'problem': f'{GYM}/problem/4'}
