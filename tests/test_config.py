import pytest

from psh import cli, folders
from test_push import home, signed_in, site  # noqa: F401


def test_psh_alone_and_help_show_the_overview(capsys):
    assert cli.main([]) == 0
    alone = capsys.readouterr().out
    assert cli.main(['help']) == 0
    assert capsys.readouterr().out == alone and 'psh new LINK' in alone


def test_the_overview_names_every_command():
    [commands] = [action.choices for action in cli.build_parser()._actions if action.choices]
    assert not [name for name in commands if name != 'help' and f'psh {name}' not in cli.OVERVIEW]


def test_help_of_a_command(capsys):
    with pytest.raises(SystemExit) as end:
        cli.main(['help', 'run'])
    assert end.value.code == 0 and '--check' in capsys.readouterr().out
    with pytest.raises(SystemExit) as end:
        cli.main(['help', 'nothing'])
    assert end.value.code == 2


def test_config_shows_defaults_and_the_account(signed_in, capsys):
    assert cli.main(['config']) == 0
    out = capsys.readouterr().out
    assert '10 s' in out and '1024 MB' in out and out.count('(default)') == 3 and 'me@example.com' in out
    assert not folders.config_path().exists()


def test_config_without_an_account(home, capsys):
    assert cli.main(['config']) == 0
    assert 'psh login' in capsys.readouterr().out


def test_config_changes_one_line(home, capsys):
    assert cli.main(['config', 'time', '2.5']) == 0
    folders.config_path().write_text('# mine\n' + folders.config_path().read_text())
    assert cli.main(['config', 'memory', '512']) == 0
    assert cli.main(['config', 'practice', '.']) == 0
    assert '2.5 s' in capsys.readouterr().out
    assert folders.config_path().read_text() == f'practice = "{home}"\nmemory = 512\n# mine\ntime = 2.5\n'
    assert cli.main(['config', 'time', '3']) == 0
    assert cli.main(['config', 'memory', 'default']) == 0
    assert cli.main(['config', 'memory', 'default']) == 0
    assert folders.load_config() == {'practice': str(home), 'time': 3}


@pytest.mark.parametrize('words', [['time'], ['time', '0'], ['time', 'x'], ['memory', '1.5'], ['practice', '/no/such/folder']])
def test_wrong_settings_are_refused(home, capsys, words):
    assert cli.main(['config', *words]) == 2
    assert capsys.readouterr().err and not folders.config_path().exists()
