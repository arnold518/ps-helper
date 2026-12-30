import re

import pytest

from psh import PshError, cli, folders, runner, samples, sources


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
    for name in ('10.in', '2.in', '2.ans', '10.out', 'in', 'in2', 'ans2', 'out', 'out2', 'fish.in',
                 'sample_input.txt', 'main', 'notes.txt'):
        (home / name).write_text('')
    found = {path.name: getattr(samples.answer_for(path), 'name', None) for path in samples.find_inputs(home)}
    assert found == {'2.in': '2.ans', '10.in': None, 'in': None, 'in2': 'ans2'}
    assert list(found)[:2] == ['2.in', '10.in']


@pytest.mark.parametrize('name, answer', [('1.in', '1.ans'), ('in', 'ans'), ('in3', 'ans3'), ('fish.in', 'fish.ans'),
                                          ('input.01.txt', 'input.01.ans'), ('grader.in.2', 'grader.in.2.ans')])
def test_answer_names(home, name, answer):
    assert samples.beside(home / name, 'ans').name == answer


def test_saved_output_never_replaces_the_users_file(home):
    path = home / '1.in'
    path.write_text('')
    assert samples.save_output(path, b'one') and samples.save_output(path, b'two')
    assert (home / '1.out').read_bytes() == b'two'
    (home / '1.out').write_text('edited')
    assert not samples.save_output(path, b'three')
    assert (home / '1.out').read_text() == 'edited'
    assert sorted(p.name for p in home.iterdir()) == ['1.in', '1.out']


# --- sources

def test_main_is_found_only_in_code(home):
    for text, found in (('int main() {}', True), ('signed main(){}', True), ('void main2() {}', False),
                        ('// int main() {}\nint f();', False), ('/* int main()\n{} */', False),
                        ('auto s = "main()";', False), ('auto s = "//"; int main() {}', True)):
        (home / 'a.cpp').write_text(text)
        assert sources.has_main(home / 'a.cpp') == found, text


def test_fixed_names(home):
    (home / 'a.cpp').write_text("""
        // freopen("no.in", "r", stdin);
        freopen("horses.in", "r", stdin); FILE *f = fopen( "log.txt","w" );
        ifstream fin("b.in"); std::ofstream out{"b.out"}; ifstream g(argv[1]); fopen("/dev/tty", "r");""")
    assert sources.fixed_names([home / 'a.cpp']) == (['horses.in', 'b.in'], ['log.txt', 'b.out'])


def test_compare():
    same = samples.first_difference
    assert same('1 2\n3\n', '1  2\n\n3') is None
    assert same('1 2\n3', '1 2\n4') == 'output line 2: expected 3, got 4'
    assert 'ends early' in same('1 2', '1')
    assert 'extra output on line 2' in same('1', '1\n2')
    assert same('YES', 'Yes')


def test_compare_decimals():
    same = samples.first_difference
    assert same('0.5 1.50', '0.500000 1.5000001') is None
    assert same('2000000.0', '2000001') is None  # relative error
    assert same('1e-3', '0.001') is None
    assert same('0.5', '0.50001')
    assert same('0.5', '0.50001', 1e-4) is None
    assert same('0.5', '0.50000001', 1e-9)
    # Whole numbers are exact, even with -e.
    assert same('1000000000000000001', '1000000000000000002', 1e-6)
    assert same('10000000', '10000001', 1e-6)
    # A decimal for a whole number is accepted only on request, and psh says so.
    assert '-e 1e-6 accepts this' in same('3', '3.000')
    assert 'accepts this' not in same('3', '3.5')
    assert same('3', '3.0000001', 1e-6) is None
    for word in ('nan', 'inf', '1_0', '1e999'):
        assert same('10.0', word, 1e-6)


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
    assert 'expected 5, got 4' in out and '1 OK, 1 failed: 2.in, 1 without an answer: 3.in' in out
    assert '  input\n    2 2\n  expected\n    5\n  output\n    4\n' in out
    assert '    1 2\n' not in out and '  input\n    4 4\n' in out
    assert (home / '1.out').read_text() == '3\n' and (home / '2.ans').read_text() == '5\n'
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
    assert 'only raft.cpp raft2.cpp. ' in capfd.readouterr().err


def test_a_grader_is_added(home, capfd):
    (home / 'grader.cpp').write_text('#include <cstdio>\nint f();int main(){printf("%d",f());fputs("Correct",stderr);}')
    (home / 'fish.cpp').write_text('int f(){return 7;}')
    (home / 'fish.h').write_text('')
    (home / 'main.cpp').write_text('not used')
    (home / '1.in').write_text('')
    assert cli.main(['run']) == 0
    out = capfd.readouterr().out
    assert '    7\n' in out and '  stderr\n    Correct\n' in out
    (home / 'own.cpp').write_text('#include <cstdio>\nint main(){printf("own");}')
    assert cli.main(['run', 'own.cpp']) == 0
    assert '    own\n' in capfd.readouterr().out


def test_the_solution_in_psh_toml(home, capfd):
    (home / 'psh.toml').write_text('solution = ["b.cpp"]')
    (home / 'a.cpp').write_text('x')
    solution(home, 'int main(){puts("b");}', 'b.cpp')
    (home / '1.in').write_text('')
    assert cli.main(['run']) == 0
    (home / 'b.cpp').unlink()
    assert cli.main(['run']) == 2
    assert 'named in psh.toml' in capfd.readouterr().err


def test_empty_inputs_are_skipped(home, capfd):
    solution(home, 'int main(){puts("x");}')
    (home / '1.in').write_text('\n')
    (home / '2.in').write_text('5')
    assert cli.main(['run']) == 0
    out = capfd.readouterr().out
    assert 'Skipped, empty: 1.in' in out and '1.in  ' not in out
    assert cli.main(['run', '1.in']) == 0
    assert 'the input is empty' in capfd.readouterr().out


@pytest.mark.parametrize('opening, name', [
    ('freopen("horses.in","r",stdin);freopen("horses.out","w",stdout);', 'horses.in'),
    ('freopen("horses.in","r",stdin);fclose(fopen("log.txt","w"));', '1.in')])
def test_fixed_file_names(home, capfd, opening, name):
    solution(home, SUM.replace('int a,b;', 'int a,b;' + opening))
    (home / name).write_text('1 2')
    (home / name).with_suffix('.ans').write_text('3')
    (home / '1.ans').write_text('3')
    before = {path.name for path in home.iterdir()}
    assert cli.main(['run', name]) == 0
    assert 'temporary folder' in capfd.readouterr().out
    # Only the program and the saved output are new.
    assert {path.name for path in home.iterdir()} - before == {'main', name.replace('.in', '.out')}


def test_a_users_out_file_is_reported(home, capfd):
    solution(home, SUM)
    (home / '01.in').write_text('1 2')
    (home / '01.out').write_text('4')
    assert cli.main(['run']) == 0
    out = capfd.readouterr().out
    assert 'no answer file' in out and 'Not saved' in out and '01.out' in out
    assert (home / '01.out').read_text() == '4'


@pytest.mark.parametrize('body, message', [
    ('int main(){\nstd::vector<int> v(3);volatile int i=1<<28;\nreturn v[i];}', 'main  main.cpp:8'),
    ('int f(int n){volatile char pad[9999];pad[0]=n;\nreturn f(n+1)+pad[0];}\nint main(){return f(0);}', 'stack-overflow'),
    ('int main(){raise(SIGSEGV);}', 'checks'),
])
def test_a_crash_is_run_again_with_checks(home, capfd, body, message):
    solution(home, '#include <csignal>\n' + body)
    (home / '1.in').write_text('1')
    assert cli.main(['run']) == 1
    out = capfd.readouterr().out
    assert 'CRASH (SIGSEGV)' in out and message in out and '/usr/' not in out.split('  checks')[-1]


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
    # About 800 MB of stack.
    solution(home, 'int f(int n){volatile char pad[800];pad[0]=1;if(!n)return 0;int r=f(n-1);return r+pad[0];}'
                   'int main(){return f(960000)!=960000;}')
    (home / '1.in').write_text('')
    assert cli.main(['run']) == 0
    assert cli.main(['run', '-i']) == 0
    assert cli.main(['run', '-m', '512']) == 1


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
