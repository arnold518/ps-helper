import pytest

from psh import PshError, cli, fetch, folders, samples
from test_push import GYM, home, signed_in, site, write  # noqa: F401

HEADER = '#include <cstdio>\n'
SUM = HEADER + 'int main(){int a,b;scanf("%d%d",&a,&b);printf("%d\\n",a+b);}'


def part(data):
    return {'data': data, 'source': 'collected', 'sourceUrl': None, 'updatedAt': None}


def found(pairs=(), grader=None, **info):
    parts = {'samples': part([{'input': given, 'output': expected} for given, expected in pairs])} if pairs else {}
    if grader:
        parts['grader'] = part([{'name': name, 'text': text} for name, text in grader.items()])
    return parts | ({'type': part(info)} if info else {})


def reply(data=None, status=200, **job):
    if data is None:
        return status, {'ok': True, 'job': {'jobId': 'j', 'status': 'QUEUED', **job}}
    return status, {'ok': True, 'data': data}


@pytest.fixture
def contest(home, signed_in, monkeypatch):
    monkeypatch.setattr(fetch.time, 'sleep', lambda seconds: None)
    folders.write_setting(home, 'contest', GYM)
    folders.add_problems(home, ['AA', 'BB', 'C1'])
    return home


def about(number, **more):
    return {'title': f'Task {number}', 'problem': f'{GYM}/problem/{number}', **more}


def names(folder):
    return sorted(path.name for path in folder.iterdir())


# --- psh fetch

def test_fetch_writes_samples_and_types(contest, signed_in, capsys):
    signed_in.testing = {'p1': found([('1 2\n', '3\n'), ('4\n', None)], kind='batch', specialJudge=False),
                         'p2': found([('1\n', '1\n')], kind='batch', specialJudge=True, tolerance=1e-9, timeMs=1500, memoryMb=256),
                         'p3': found(kind='interactive')}
    assert cli.main(['fetch']) == 0
    out = capsys.readouterr().out
    assert 'AA → A  2 samples' in out and 'BB → B  1 sample\n' in out and 'C1 → C1  interactive' in out
    assert names(contest / 'AA') == ['1.ans', '1.in', '2.in', 'main.cpp', 'psh.toml']
    assert (contest / 'AA/1.in').read_text() == '1 2\n' and (contest / 'AA/1.ans').read_text() == '3\n'
    # An ordinary problem says so too: a missing line means unknown.
    assert (contest / 'AA/psh.toml').read_text() == \
        f'title = "Task 1"\nproblem = "{GYM}/problem/1"\ntype = "batch"\nspecial_judge = false\n'
    assert (contest / 'BB/psh.toml').read_text() == \
        f'title = "Task 2"\nproblem = "{GYM}/problem/2"\ntype = "batch"\nspecial_judge = true\ntolerance = 1e-09\n'
    assert folders.read_settings(contest / 'C1') == about(3, type='interactive')
    assert not [path for path, _, _ in signed_in.calls if path.endswith('/fetch')]
    assert cli.main(['fetch']) == 0
    assert '2 samples, already here' in capsys.readouterr().out
    assert names(contest / 'AA') == ['1.ans', '1.in', '2.in', 'main.cpp', 'psh.toml']


def test_fetch_keeps_what_is_there(contest, signed_in):
    folder = contest / 'AA'
    write(folder, in2='1   2\n\n', psh_toml='type = "batch"\n')
    (folder / '1.in').write_text('mine')
    (folder / '2.ans').write_text('mine too')
    signed_in.testing = {'p1': found([('1 2\n', '3\n'), ('5\n', '6\n')], kind='interactive')}
    (contest / 'BB/psh.toml').write_text('problem = "https://qoj.ac/problem/4"\n')
    signed_in.testing['p4'] = found([('7\n', '7\n')], timeMs=1000)
    cli.main(['fetch'])
    assert {name: (folder / name).read_text() for name in ('1.in', '2.ans', 'ans2', '3.in', '3.ans')} == \
        {'1.in': 'mine', '2.ans': 'mine too', 'ans2': '3\n', '3.in': '5\n', '3.ans': '6\n'}
    assert not (folder / '1.ans').exists() and not (folder / '2.in').exists()
    assert folders.read_settings(folder) == about(1, type='batch')
    assert (contest / 'BB/1.in').read_text() == '7\n'
    assert folders.read_settings(contest / 'BB') == about(4) | {'problem': 'https://qoj.ac/problem/4'}


def test_missing_samples_come_from_the_judge(contest, signed_in, monkeypatch, capsys):
    monkeypatch.chdir(contest / 'AA')
    signed_in.judged = {'p1': [reply(status=202), reply(status=202), reply(found([('1\n', '2\n')], kind='batch'))]}
    assert cli.main(['fetch']) == 0
    assert (contest / 'AA/1.ans').read_text() == '2\n'
    bodies = [body for path, body, _ in signed_in.calls if path.endswith('/testing/fetch')]
    assert bodies == [{'problemId': 'p1'}, {'problemId': 'p1', 'jobId': 'j'}, {'problemId': 'p1', 'jobId': 'j'}]


def test_one_problem_without_samples_does_not_stop_the_others(contest, signed_in, capsys):
    signed_in.testing = {'p1': found(timeMs=2000), 'p3': found([('1\n', '1\n')])}
    signed_in.judged = {'p2': [reply(status=202, message='The crawler is offline.')]}
    assert cli.main(['fetch']) == 1
    out = capsys.readouterr().out
    assert 'no readable samples' in out and f'{GYM}/problem/1' in out and 'crawler is offline' in out and 'C1 → C1  1 sample' in out
    assert folders.read_settings(contest / 'AA') == about(1)
    assert folders.read_settings(contest / 'BB') == about(2)


def test_an_offline_crawler_is_asked_once(contest, signed_in):
    signed_in.judged = {f'p{n}': [reply(status=202, message='The crawler is offline.')] for n in (1, 2, 3)}
    assert cli.main(['fetch']) == 1
    assert len([path for path, _, _ in signed_in.calls if path.endswith('/testing/fetch')]) == 1


def test_fetch_needs_a_link(home, signed_in, capsys):
    folders.add_problems(home, ['AA'])
    assert cli.main(['fetch']) == 2
    assert 'not linked' in capsys.readouterr().err


def test_a_renamed_folder_is_still_its_problem(contest, signed_in, monkeypatch, capsys):
    signed_in.testing = {f'p{n}': found([('1\n', '1\n')]) for n in (1, 2, 3)}
    assert cli.main(['fetch']) == 0
    (contest / 'AA').rename(contest / 'first')
    (contest / 'first/main.cpp').write_text('done')
    monkeypatch.chdir(contest / 'first')
    assert cli.main(['push']) == 0
    assert 'first → A' in capsys.readouterr().out and signed_in.saved['p1']


# --- graders

GRADER = {'grader.cpp': HEADER + '#include "fish.h"\nint main(){int a,b;scanf("%d%d",&a,&b);printf("%d\\n",fish(a,b));}',
          'fish.h': 'int fish(int a,int b);\n', 'fish.cpp': '#include "fish.h"\nint fish(int a,int b){return 0;}\n'}


def test_a_grader_problem_from_fetch_to_push(contest, signed_in, monkeypatch, capfd):
    folder = contest / 'AA'
    signed_in.testing = {'p1': found([('1 2\n', '3\n')], GRADER, kind='grader')}
    monkeypatch.chdir(folder)
    assert cli.main(['fetch']) == 0
    assert 'grader, new files: grader.cpp fish.h fish.cpp, 1 sample' in capfd.readouterr().out
    # The example solution is not an attempt.
    assert cli.main(['push']) == 0
    assert 'nothing written yet' in capfd.readouterr().out
    assert cli.main(['run']) == 1
    out = capfd.readouterr().out
    assert 'Compiling fish.cpp grader.cpp' in out and 'expected 3, got 0' in out
    (folder / 'fish.cpp').write_text('#include "fish.h"\nint fish(int a,int b){return a+b;}\n')
    assert cli.main(['run']) == 0
    assert cli.main(['push']) == 0
    assert [file['name'] for file in signed_in.saved['p1'][-1]['files']] == ['fish.cpp']
    assert cli.main(['fetch']) == 0
    assert 'a+b' in (folder / 'fish.cpp').read_text()


def test_the_example_does_not_replace_a_started_solution(contest, signed_in):
    signed_in.testing = {'p1': found([('1 2\n', '3\n')], GRADER, kind='grader')}
    (contest / 'AA/main.cpp').write_text('#include "fish.h"\nint fish(int a,int b){return a+b;}\n')
    cli.main(['fetch'])
    assert 'fish.cpp' not in names(contest / 'AA') and 'grader.cpp' in names(contest / 'AA')


def test_two_programs_and_their_grader(contest, signed_in, monkeypatch, capfd):
    files = {'Alice.cpp': '#include "Alicelib.h"\nint alice(int a){return a;}\n', 'Alicelib.h': 'int alice(int a);\n',
             'Bob.cpp': '#include "Boblib.h"\nint bob(int a){return a;}\n', 'Boblib.h': 'int bob(int a);\n',
             'grader.cpp': HEADER + '#include "Alicelib.h"\n#include "Boblib.h"\nint main(){int a;scanf("%d",&a);printf("%d",bob(alice(a)));}\n'}
    signed_in.testing = {'p1': found([('7\n', '7\n')], files, kind='communication')}
    monkeypatch.chdir(contest / 'AA')
    assert cli.main(['fetch']) == 0
    assert folders.read_settings(contest / 'AA')['solution'] == ['Alice.cpp', 'Bob.cpp']
    assert cli.main(['run']) == 0
    assert 'Compiling Alice.cpp Bob.cpp grader.cpp' in capfd.readouterr().out


def test_a_library_is_not_the_solution(contest, signed_in, monkeypatch, capfd):
    folder = contest / 'AA'
    signed_in.testing = {'p1': found([('4\n', '5\n')], {'huntlib.cpp': '#include "huntlib.h"\nint next(int a){return a+1;}\n',
                                                       'huntlib.h': 'int next(int a);\n'}, kind='interactive')}
    (folder / 'main.cpp').write_text(HEADER + '#include "huntlib.h"\nint main(){int a;scanf("%d",&a);printf("%d",next(a));}\n')
    monkeypatch.chdir(folder)
    assert cli.main(['fetch']) == 0
    assert cli.main(['run']) == 0
    assert 'Compiling main.cpp huntlib.cpp' in capfd.readouterr().out
    assert cli.main(['push']) == 0
    assert [file['name'] for file in signed_in.saved['p1'][-1]['files']] == ['main.cpp']


def test_grader_names_stay_in_the_folder(contest):
    for name in ('../grader.cpp', '.bashrc', 'a/b.h'):
        with pytest.raises(PshError):
            fetch.write_grader(contest / 'AA', [{'name': name, 'text': 'x'}], '')
    assert names(contest / 'AA') == ['1.in', 'main.cpp']


def test_a_missing_grader_is_explained(contest, monkeypatch, capsys):
    write(contest / 'AA', main_cpp='int fish(int a){return a;}', psh_toml='type = "grader"\n')
    monkeypatch.chdir(contest / 'AA')
    assert cli.main(['run']) == 2
    assert 'needs its grader' in capsys.readouterr().err


def test_an_old_library_is_compiled_too(contest, monkeypatch):
    write(contest / 'AA', main_cpp=HEADER + 'extern "C" {\n#include "libmean.h"\n}\nint main(){printf("%d",mean());}',
          libmean_h='int mean(void);\n', psh_toml='type = "interactive"\n')
    (contest / 'AA/libmean.c').write_text('#ifdef __cplusplus\nextern "C"\n#endif\nint mean(void){return 5;}\n')
    write(contest / 'AA', in1='1', ans1='5')
    monkeypatch.chdir(contest / 'AA')
    assert cli.main(['run', 'in1']) == 0


# --- psh run with a type

@pytest.fixture
def problem(contest, monkeypatch):
    folder = contest / 'AA'
    write(folder, main_cpp=SUM)
    (folder / '1.in').write_text('1 2')
    (folder / '1.ans').write_text('4')
    monkeypatch.chdir(folder)
    return folder


def run(folder, text, *args):
    (folder / 'psh.toml').write_text(text)
    return cli.main(['run', *args])


def test_several_right_answers(problem, capfd):
    assert run(problem, '') == 1
    assert 'WRONG' in capfd.readouterr().out
    assert run(problem, 'special_judge = true\n') == 0
    out = capfd.readouterr().out
    assert 'DIFFERENT' in out and 'WRONG' not in out and 'expected 4, got 3' in out
    (problem / '1.ans').write_text('3')
    assert run(problem, 'special_judge = true\n') == 0
    assert ' OK ' in capfd.readouterr().out


def test_output_only_is_not_compared(problem, capfd):
    assert run(problem, 'type = "output_only"\n') == 0
    out = capfd.readouterr().out
    assert 'not compared' in out and 'WRONG' not in out and 'expected' not in out


def test_the_problems_own_tolerance(problem):
    write(problem, main_cpp=HEADER + 'int main(){printf("4.0001");}')
    assert run(problem, '') == 1
    assert run(problem, 'tolerance = 1e-3\n') == 0
    assert run(problem, 'tolerance = 1e-3\n', '-e', '1e-9') == 1


def test_default_limits_come_from_the_settings(problem, monkeypatch, capfd):
    used = []
    def execute(program, path, seconds, memory, *rest):
        used.append((seconds, memory // 2**20))
        return cli.runner.Result('ok', '', 0, 0, b'4', b'')
    monkeypatch.setattr(cli.runner, 'execute', execute)
    config = folders.config_dir() / 'config.toml'
    # Limits in psh.toml, which psh fetch wrote for a day, mean nothing now.
    assert run(problem, 'time = 1.0\nmemory = 64\n') == 0
    config.write_text('time = 2.5\nmemory = 512\n')
    assert run(problem, '') == 0
    assert run(problem, '', '-t', '3', '-m', '100') == 0
    assert used == [(10, 1024), (2.5, 512), (3, 100)]
    config.write_text('time = "2"\n')
    assert run(problem, '') == 2
    assert 'time must be a positive number' in capfd.readouterr().err


def test_interactive_problems_run_in_the_terminal(problem, monkeypatch, capfd):
    used = []
    monkeypatch.setattr(cli.runner, 'execute_by_hand', lambda program, memory: used.append(memory) or 0)
    assert run(problem, 'type = "interactive"\n') == 0
    assert used == [1024 * 2**20] and 'answer as the judge would' in capfd.readouterr().out
    # Named inputs are used all the same.
    assert run(problem, 'type = "interactive"\n', '1.in') == 1
    assert len(used) == 1


def test_communication_needs_a_grader(problem, capsys):
    assert run(problem, 'type = "communication"\n') == 2
    assert 'needs its grader.cpp' in capsys.readouterr().err


def test_an_untouched_template_is_named(contest, monkeypatch, capfd):
    monkeypatch.chdir(contest / 'BB')
    assert cli.main(['run']) == 2
    assert 'nothing is written yet' in capfd.readouterr().err


@pytest.mark.parametrize('text', ['type = "x"', 'type = 1', 'special_judge = 1', 'tolerance = true', 'tolerance = "2"', 'tolerance = 0'])
def test_wrong_settings_are_refused(tmp_path, text):
    (tmp_path / 'psh.toml').write_text(text)
    with pytest.raises(PshError, match='must be'):
        folders.read_settings(tmp_path)
