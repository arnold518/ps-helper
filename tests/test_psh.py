import re

import pytest

from psh import PshError, cli, folders, runner, samples


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
    monkeypatch.setenv('XDG_CACHE_HOME', str(tmp_path / 'cache'))
    work = tmp_path / 'work'
    work.mkdir()
    monkeypatch.chdir(work)
    return work


def configure(home, text):
    path = home.parent / 'config' / 'psh' / 'config.toml'
    path.parent.mkdir(parents=True)
    path.write_text(text)


# --- new

def test_names():
    assert folders.folder_names(['3']) == ['AA', 'BB', 'CC']
    assert folders.folder_names(['a', 'B1', 'A']) == ['AA', 'B1']
    for bad in (['0'], ['27'], ['../x'], ['3', '4']):
        with pytest.raises(PshError):
            folders.folder_names(bad)


def test_new_fills_todays_folder(home, capsys):
    assert cli.main(['new', '2']) == 0
    [day] = home.iterdir()
    assert re.fullmatch(r'\d{8}', day.name)
    assert sorted(p.name for p in day.iterdir()) == ['AA', 'BB']
    assert (day / 'AA/main.cpp').read_bytes() == folders.PACKAGED_TEMPLATE.read_bytes()
    assert (day / 'AA/1.in').read_bytes() == b''
    assert f'cd {day}' in capsys.readouterr().out


def test_new_always_starts_another_contest(home, monkeypatch):
    for _ in range(3):
        assert cli.main(['new', '1']) == 0
        monkeypatch.chdir(sorted(home.iterdir())[0] / 'AA')
    first, second, third = sorted(p.name for p in home.iterdir())
    assert (second, third) == (first + '-2', first + '-3')


def test_new_with_an_existing_name_changes_nothing(home, capsys):
    (home / 'mock').mkdir()
    assert cli.main(['new', '1', '-n', 'mock']) == 2
    assert 'psh add' in capsys.readouterr().err
    assert not list((home / 'mock').iterdir())


def test_named_contest_goes_beside_the_current_one(home, monkeypatch):
    (home / '20260101').mkdir()
    monkeypatch.chdir(home / '20260101')
    assert cli.main(['new', '1', '-n', 'mock']) == 0
    assert (home / 'mock/AA/main.cpp').exists()


# --- add

def test_add_never_changes_existing_work(home, monkeypatch, capsys):
    day = home / '20260101'
    (day / 'AA').mkdir(parents=True)
    (day / 'AA/main.cpp').write_text('mine')
    (day / 'BB').mkdir()
    (day / 'BB/in').write_text('5')
    (day / 'template.cpp').write_text('day')
    monkeypatch.chdir(day / 'AA')
    assert cli.main(['add', 'A', 'b', 'c']) == 0
    assert (day / 'AA/main.cpp').read_text() == 'mine'
    assert [p.name for p in (day / 'BB').iterdir()] == ['in']
    assert (day / 'CC/main.cpp').read_text() == 'day'
    assert capsys.readouterr().out == f'Created CC in {day}\nAlready there: AA BB\n'


def test_add_finds_a_named_contest(home, monkeypatch):
    assert cli.main(['new', '1', '-n', 'mock']) == 0
    for place in ('mock', 'mock/AA'):
        monkeypatch.chdir(home / place)
        assert cli.main(['add', 'B', 'C1']) == 0
    assert sorted(p.name for p in (home / 'mock').iterdir()) == ['AA', 'BB', 'C1']


def test_add_needs_a_contest_and_labels(home, monkeypatch, capsys):
    (home / '20260101').mkdir()
    (home / '20260101/main.cpp').write_text('')
    assert cli.main(['add', 'D']) == 2
    assert 'not a contest folder' in capsys.readouterr().err
    monkeypatch.chdir(home / '20260101')
    assert cli.main(['add', '3']) == 2
    assert [p.name for p in (home / '20260101').iterdir()] == ['main.cpp']


def test_new_uses_the_configured_folder_and_template(home):
    practice = home.parent / 'practice'
    practice.mkdir()
    configure(home, f'practice = "{practice}"')
    (home.parent / 'config/psh/template.cpp').write_text('own')
    assert cli.main(['new', '1', '-n', 'mock']) == 0
    assert (practice / 'mock/AA/main.cpp').read_text() == 'own'
    assert not list(home.iterdir())


def test_new_from_inside_a_problem_goes_beside_the_old_contest(home, monkeypatch):
    inside = home / '20260101/AA'
    inside.mkdir(parents=True)
    monkeypatch.chdir(inside)
    assert cli.main(['new', '1']) == 0
    assert not list(inside.iterdir())
    assert len(list(home.iterdir())) == 2


def test_only_real_dates_count_as_contest_folders():
    for name in ('20261228', '20261228-2', '20261228_mock'):
        assert folders.is_dated(name)
    for name in ('466366505043', '20261399', 'mock', '2026'):
        assert not folders.is_dated(name)


def test_bad_config_and_missing_folder_are_reported(home, capsys):
    configure(home, 'practice = "/does/not/exist"')
    assert cli.main(['new', '1']) == 2
    assert 'does not exist' in capsys.readouterr().err


# --- samples

def test_inputs_and_answers(home):
    for name in ('10.in', '2.in', '2.ans', '10.out', 'in', 'in2', 'ans2', 'out', 'out2', 'input.01.txt',
                 'output.01.txt', 'sample_input.txt', 'main', 'notes.txt'):
        (home / name).write_text('')
    found = {path.name: getattr(samples.answer_for(path), 'name', None) for path in samples.find_inputs(home)}
    assert found == {'2.in': '2.ans', '10.in': '10.out', 'in': None, 'in2': 'ans2',
                     'input.01.txt': 'output.01.txt', 'sample_input.txt': None}
    assert list(found)[:2] == ['2.in', '10.in']


def test_compare():
    same = samples.first_difference
    assert same('1 2\n3\n', '1  2\n\n3') is None
    assert same('1 2\n3', '1 2\n4') == 'output line 2: expected 3, got 4'
    assert 'ends early' in same('1 2', '1')
    assert 'extra output on line 2' in same('1', '1\n2')
    assert same('0.5', '0.50000001')
    assert same('0.5', '0.50000001', 1e-6) is None
    assert same('nan', '1', 1e-6)


# --- run

def solution(home, body, name='main.cpp'):
    (home / name).write_text('#include <cstdio>\n#include <cstdlib>\n#include <cstring>\n#include <vector>\n' + body)


SUM = 'int main(){int a,b;scanf("%d%d",&a,&b);printf("%d\\n",a+b);}'


def test_run_reports_each_sample(home, capfd):
    solution(home, SUM)
    (home / '1.in').write_text('1 2')
    (home / '1.ans').write_text('3\n')
    (home / '2.in').write_text('2 2')
    (home / '2.ans').write_text('5\n')
    (home / '3.in').write_text('4 4')
    assert cli.main(['run']) == 1
    out = capfd.readouterr().out
    assert '1.in  OK' in out and '2.in  WRONG' in out and '3.in  no answer file' in out
    assert 'expected 5, got 4' in out and '1 OK, 1 failed' in out
    assert cli.main(['run', '1.in', '3.in']) == 0


def test_run_chooses_sources(home, capfd):
    (home / 'one.cpp').write_text('int f(){return 7;}')
    (home / 'grader.cpp').write_text('#include <cstdio>\nint f();int main(){printf("%d",f());}')
    (home / 'in').write_text('')
    assert cli.main(['run', 'one.cpp', 'grader.cpp']) == 0
    out = capfd.readouterr().out
    assert '7' in out and 'the input is empty' in out


def test_run_without_main(home, capfd):
    assert cli.main(['run']) == 2
    (home / 'raft.cpp').write_text('int main(){}')
    (home / '1.in').write_text('')
    assert cli.main(['run']) == 0
    (home / 'raft2.cpp').write_text('int main(){}')
    assert cli.main(['run']) == 2
    assert 'psh run raft.cpp raft2.cpp' in capfd.readouterr().err


def test_compile_error(home):
    solution(home, 'int main(){ return x; }')
    (home / '1.in').write_text('')
    assert cli.main(['run']) == 2


@pytest.mark.parametrize('body, options, message', [
    ('int main(){for(volatile int i=0;;)i=i;}', ['-t', '0.3'], 'TIME LIMIT'),
    ('int main(){for(;;)puts("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa");}', [], 'OUTPUT LIMIT'),
    ('int main(){std::vector<char*> v;for(;;){char*p=new char[1<<24];memset(p,1,1<<24);v.push_back(p);}}',
     ['-m', '256'], 'CRASH (SIGABRT)'),
    ('int main(){volatile int*volatile p=0;*p=1;}', [], 'CRASH (SIGSEGV)'),
    ('int main(){return 3;}', [], 'CRASH (exit code 3)'),
])
def test_limits(home, capfd, body, options, message):
    solution(home, body)
    (home / '1.in').write_text('')
    assert cli.main(['run', *options]) == 1
    assert message in capfd.readouterr().out


def test_deep_recursion_is_allowed(home):
    solution(home, 'int f(int n){volatile char pad[64];pad[0]=n;return n?f(n-1)+pad[0]*0+1:0;}'
                   'int main(){return f(1000000)!=1000000;}')
    (home / '1.in').write_text('')
    assert cli.main(['run']) == 0


@pytest.mark.parametrize('body, message', [
    ('int main(){std::vector<int> v(3);volatile int i=3;return v[i];}', 'stl_vector.h'),
    ('int main(){volatile int a=2147483647;a=a+1;}', 'signed integer overflow'),
    ('int main(){std::vector<char*> v;for(;;){char*p=(char*)malloc(1<<24);memset(p,1,1<<24);v.push_back(p);}}',
     'hard rss limit'),
])
def test_check_mode(home, capfd, body, message):
    solution(home, body)
    (home / '1.in').write_text('')
    assert cli.main(['run', '-g', '-m', '512']) == 1
    assert message in capfd.readouterr().out


def test_bits_header_is_prepared_once(home, capfd):
    (home / 'main.cpp').write_text('#include <bits/stdc++.h>\nint main(){std::cout<<1;}')
    (home / '1.in').write_text('')
    assert cli.main(['run']) == 0
    assert 'first time only' in capfd.readouterr().err
    assert len(list((home.parent / 'cache/psh/pch').glob('*/bits/stdc++.h.gch'))) == 1
    assert cli.main(['run']) == 0
    assert 'first time only' not in capfd.readouterr().err
    assert runner.cache_dir().is_dir()
