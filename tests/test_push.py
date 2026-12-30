import json
import stat
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from psh import PshError, account, cli, folders, link, push

GYM = 'https://codeforces.com/gym/105789'


class Site:
    """The site, its sign-in server and its API, on one local port."""

    def __init__(self):
        self.calls, self.saved, self.refresh, self.access = [], {}, 'r1', 'a1'
        self.reject = {}
        # What /problem/testing has, and the replies of its judge route, by problem.
        self.testing, self.judged = {}, {}
        self.state = {'practiceRecords': [{'id': 'old', 'contestId': 'c1', 'date': '2025-01-01'},
                                          {'id': 'day', 'contestId': 'c1', 'date': '2026-12-27'}],
                      'catalog': {'contests': [{'id': 'c1', 'title': 'Latin America', 'problems': [
                          {'index': 'A', 'problemId': 'p1'}, {'index': 'B', 'problemId': 'p2'},
                          {'index': 'C1', 'problemId': 'p3'}], 'link': {'cf': GYM, 'qoj': None}}],
                          'problems': [{'id': f'p{n}', 'title': f'Task {n}',
                                        'link': {'cf': f'{GYM}/problem/{n}', 'qoj': f'https://qoj.ac/problem/{n}'}}
                                       for n in range(1, 5)]}}
        site = self

        class Handler(BaseHTTPRequestHandler):
            def reply(self, status, value, raw=False):
                data = value.encode() if raw else json.dumps(value).encode()
                self.send_response(status)
                if status == 302:
                    self.send_header('Location', site.url + '/elsewhere')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self.do_POST()

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or 'null')
                site.calls.append((self.path, body, self.headers.get('Authorization')))
                self.reply(*site.answer(self.path, body, self.headers))

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()

    def answer(self, path, body, headers):
        if path == '/config.js':
            config = {'apiBase': self.url + '/api', 'supabaseUrl': self.url, 'supabaseAnonKey': 'public'}
            return 200, f'globalThis.PS_CHECKLIST_CONFIG = {json.dumps(config)};', True
        if path.startswith('/auth/v1/token'):
            assert headers['apikey'] == 'public'
            if body not in ({'email': 'me@example.com', 'password': 'secret'}, {'refresh_token': self.refresh}):
                return 400, {'msg': 'Invalid login credentials'}
            self.refresh += 'x'
            self.access += 'x'
            return 200, {'access_token': self.access, 'refresh_token': self.refresh, 'expires_in': 3600}
        if headers['Authorization'] != 'Bearer ' + self.access:
            return 401, {'ok': False, 'error': {'message': 'Sign in again.'}}
        if path == '/api/user/state':
            return 200, {'ok': True, 'data': self.state}
        if path == '/api/problem/testing':
            return 200, {'ok': True, 'data': {key: self.testing[key] for key in body['problemIds'] if key in self.testing}}
        if path == '/api/problem/testing/fetch':
            missing = 404, {'ok': False, 'error': {'message': 'The judge page has no readable samples.'}}
            return self.judged.get(body['problemId'], [missing]).pop(0)
        if body['problemId'] in self.reject:
            status = self.reject[body['problemId']]
            return status, {'ok': False, 'error': {'message': f'refused {status}'}}
        versions = self.saved.setdefault(body['problemId'], [])
        created = not versions or versions[-1]['files'] != body['files']
        if created:
            versions.append(body)
        return 200, {'ok': True, 'data': {'id': 'x', 'version': len(versions), 'created': created}}


@pytest.fixture
def site():
    site = Site()
    yield site
    site.server.shutdown()
    site.server.server_close()


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
    contest = tmp_path / '20261228'
    contest.mkdir()
    monkeypatch.chdir(contest)
    return contest


@pytest.fixture
def signed_in(site):
    account.login(site.url + '/', 'me@example.com', 'secret')
    return site


def write(folder, **files):
    folder.mkdir(exist_ok=True)
    for name, text in files.items():
        (folder / name.replace('_', '.')).write_text(text)


# --- login

def test_login_keeps_a_private_session_without_the_password(site, home, monkeypatch, capsys):
    monkeypatch.setattr('builtins.input', lambda prompt: ' me@example.com ')
    monkeypatch.setattr('getpass.getpass', lambda prompt: 'secret')
    assert cli.main(['login', '--site', site.url]) == 0
    path = account.session_path()
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert 'secret' not in path.read_text()
    assert 'me@example.com' in capsys.readouterr().out
    assert [p.name for p in path.parent.iterdir()] == ['session.json']


def test_a_wrong_password_keeps_the_old_session(signed_in):
    before = account.session_path().read_text()
    with pytest.raises(PshError, match='Invalid login credentials'):
        account.login(signed_in.url, 'me@example.com', 'wrong')
    assert account.session_path().read_text() == before


def test_the_password_is_only_sent_over_https():
    with pytest.raises(PshError, match='https'):
        account.request('http://example.com/auth', {'password': 'x'})


def test_a_redirect_is_not_followed(signed_in, monkeypatch):
    monkeypatch.setattr(signed_in, 'answer', lambda *args: (302, {}))
    with pytest.raises(PshError, match='302'):
        account.call('/user/state')
    assert signed_in.calls[-1][0] == '/api/user/state'


@pytest.mark.parametrize('change', [lambda session: session.update(expires=time.time()),
                                    lambda session: session.update(access='revoked')])
def test_an_old_session_is_renewed_once(signed_in, change):
    session = account.read_session()
    change(session)
    account.write_session(session)
    assert account.call('/user/state') == signed_in.state
    assert account.read_session()['access'] == signed_in.access
    assert sum('refresh_token' in path for path, *_ in signed_in.calls) == 1


def test_an_ended_session_asks_to_sign_in(signed_in, capsys, home):
    account.write_session({**account.read_session(), 'access': 'x', 'refresh': 'x'})
    (home / 'psh.toml').write_text(f'contest = "{GYM}"')
    write(home / 'AA', main_cpp='int main(){}')
    assert cli.main(['push']) == 2
    assert 'psh login' in capsys.readouterr().err


def test_push_needs_a_session(home, capsys):
    (home / 'psh.toml').write_text(f'contest = "{GYM}"')
    write(home / 'AA', main_cpp='int main(){}')
    assert cli.main(['push']) == 2
    assert 'not signed in' in capsys.readouterr().err


# --- push

def test_push_saves_changed_solutions(signed_in, home, capsys):
    (home / 'psh.toml').write_text(f'contest = "{GYM}/"')
    write(home / 'AA', main_cpp='int main(){}\n', brute_cpp='slow', **{'1_in': '1'})
    write(home / 'BB', main_cpp=folders.PACKAGED_TEMPLATE.read_text() + '\n')
    write(home / 'c1', only_cpp='x')
    write(home / 'notes', plan_txt='x')
    assert cli.main(['push']) == 0
    out = capsys.readouterr().out
    assert 'Latin America' in out and 'AA → A  saved, version 1' in out and 'BB → B  skipped' in out
    assert signed_in.saved == {
        'p1': [{'problemId': 'p1', 'contestId': 'c1', 'practiceId': 'day',
                'files': [{'name': 'main.cpp', 'text': 'int main(){}\n'}]}],
        'p3': [{'problemId': 'p3', 'contestId': 'c1', 'practiceId': 'day', 'files': [{'name': 'only.cpp', 'text': 'x'}]}]}
    write(home / 'AA', main_cpp='int main(){ return 0; }')
    assert cli.main(['push']) == 0
    out = capsys.readouterr().out
    assert 'AA → A  saved, version 2' in out and 'c1 → C1  no changes, version 1' in out


def test_push_in_a_problem_folder_saves_only_it(signed_in, home, monkeypatch):
    (home / 'psh.toml').write_text(f'contest = "{GYM}"')
    write(home / 'AA', main_cpp='a')
    write(home / 'BB', main_cpp='b')
    monkeypatch.chdir(home / 'BB')
    assert cli.main(['push']) == 0
    assert list(signed_in.saved) == ['p2']


def test_a_single_problem_needs_no_contest(signed_in, home, monkeypatch):
    write(home / 'castle', main_cpp='a', psh_toml='problem = "https://qoj.ac/contest/9/problem/4"')
    monkeypatch.chdir(home / 'castle')
    assert cli.main(['push']) == 0
    assert signed_in.saved == {'p4': [{'problemId': 'p4', 'files': [{'name': 'main.cpp', 'text': 'a'}]}]}


def test_one_bad_folder_does_not_stop_the_others(signed_in, home, capsys):
    (home / 'psh.toml').write_text(f'contest = "{GYM}"')
    signed_in.reject = {'p1': 400}
    write(home / 'AA', main_cpp='a')
    write(home / 'BB', x_cpp='1', y_cpp='2')
    write(home / 'CC', main_cpp='c')
    write(home / 'C1', main_cpp='c')
    assert cli.main(['push']) == 1
    out = capsys.readouterr().out
    assert 'refused 400' in out and 'several .cpp files' in out and 'CC → ?  not saved: no such problem' in out
    assert list(signed_in.saved) == ['p3']


def test_a_server_failure_stops(signed_in, home, capsys):
    (home / 'psh.toml').write_text(f'contest = "{GYM}"')
    signed_in.reject = {'p1': 503}
    write(home / 'AA', main_cpp='a')
    write(home / 'BB', main_cpp='b')
    assert cli.main(['push']) == 2
    assert 'refused 503' in capsys.readouterr().err
    assert not signed_in.saved


def test_unlinked_and_unknown(signed_in, home, capsys):
    write(home / 'AA', main_cpp='a')
    assert cli.main(['push']) == 2
    assert 'not linked' in capsys.readouterr().err
    (home / 'psh.toml').write_text('contest = "https://codeforces.com/gym/1"')
    assert cli.main(['push']) == 2
    assert 'not in your ps-checklist' in capsys.readouterr().err


def test_solution_files(tmp_path):
    folder = tmp_path / 'p'
    write(folder, fish_cpp='1', fish_h='', grader_cpp='2', main_cpp='3')
    assert push.solution_names(folder) == ['fish.cpp']
    pair = tmp_path / 'pair'
    write(pair, Alice_cpp='1', Alicelib_h='', Bob_cpp='2', Boblib_h='', grader_cpp='3')
    assert push.solution_names(pair) == ['Alice.cpp', 'Bob.cpp']
    (pair / 'psh.toml').write_text('solution = ["Bob.cpp"]')
    assert push.solution_names(pair) == ['Bob.cpp']
    (pair / 'psh.toml').write_text('solution = ["../x.cpp"]')
    with pytest.raises(PshError, match='file names'):
        push.solution_names(pair)
    (pair / 'psh.toml').write_text('solution = ["gone.cpp"]')
    with pytest.raises(PshError, match='gone.cpp'):
        push.read_solution(pair, '')


@pytest.mark.parametrize('kind, first, second', [
    ('contest', 'https://codeforces.com/gym/105789/problem/A', 'http://www.codeforces.com/gym/105789/'),
    ('contest', 'https://atcoder.jp/contests/abc109/tasks?lang=en', 'atcoder.jp/contests/abc109'),
    ('contest', 'https://doj.kr/ko/contests/dc9', 'https://doj.kr/en/contests/dc9'),
    ('problem', 'https://codeforces.com/problemset/problem/954/g', 'https://codeforces.com/contest/954/problem/G'),
    ('problem', 'https://qoj.ac/contest/2522/problem/14601', 'https://qoj.ac/problem/14601'),
])
def test_links_to_the_same_thing(kind, first, second):
    assert link.link_key(first, kind) == link.link_key(second, kind)


def test_different_problems_stay_different():
    keys = {link.link_key(address, 'problem') for address in (
        f'{GYM}/problem/A', f'{GYM}/problem/B', 'https://codeforces.com/contest/105789/problem/A')}
    assert len(keys) == 3
