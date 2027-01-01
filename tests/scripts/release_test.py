from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path('scripts/release.py').resolve()


def run_command(arguments: list[str],
                folder: Path) -> subprocess.CompletedProcess:
    '''Run a command in a folder and return its output as text.'''

    # Git ignores the user's own settings, such as signing of commits.
    environment = {
        **os.environ,
        'GIT_CONFIG_GLOBAL': os.devnull,
        'GIT_AUTHOR_NAME': 'Test',
        'GIT_AUTHOR_EMAIL': 'test@example.com',
        'GIT_COMMITTER_NAME': 'Test',
        'GIT_COMMITTER_EMAIL': 'test@example.com',
    }

    return subprocess.run(
        arguments,
        cwd = folder,
        env = environment,
        capture_output = True,
        text = True,
    )


def run_release_script(arguments: list[str],
                       folder: Path) -> subprocess.CompletedProcess:
    '''Run `scripts/release.py` in a folder.'''

    return run_command([sys.executable, str(SCRIPT), *arguments], folder)


def commit_files(folder: Path,
                 files: dict[str, str]) -> None:
    '''Write files into a git repository and commit them.'''

    for name, content in files.items():
        file = folder / name
        file.parent.mkdir(parents = True, exist_ok = True)
        file.write_text(content, encoding = 'utf-8')

    run_command(['git', 'add', '.'], folder).check_returncode()
    run_command(['git', 'commit', '-m', 'Change'], folder).check_returncode()


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    '''Git repository with one changelog file from before the first tag.'''

    run_command(['git', 'init'], tmp_path).check_returncode()
    commit_files(tmp_path, {
        'changelog.d/README.md': 'Instructions',
        'changelog.d/old.breaking.md': '- Old change.\n',
    })

    return tmp_path


@pytest.mark.parametrize(
    ('tags', 'change_types', 'requested_version', 'expected_version'),
    [
        ([], ['added'], '', ''),
        ([], ['added'], '0.1', '0.1'),
        (['v0.9'], ['fixed'], '', '0.10'),
        (['v0.9', 'v0.10'], ['breaking', 'fixed'], '', '0.11'),
        (['v1.4'], ['added', 'internal'], '', '1.5'),
        (['v1.4'], ['breaking', 'fixed'], '', '2.0'),
        (['v1.4'], ['internal'], '', ''),
        (['v1.4'], [], '', ''),
        (['v0.9'], [], '1.0', '1.0'),
    ],
    ids = [
        'first_release_is_not_automatic',
        'first_release_is_requested',
        'two_digits',
        'breaking_before_1.0',
        'feature',
        'breaking',
        'internal_only',
        'no_changelog_file',
        'requested_without_changes',
    ],
)
def test_version(repository: Path,
                 tags: list[str],
                 change_types: list[str],
                 requested_version: str,
                 expected_version: str) -> None:
    '''Version calculated from the latest tag and the added files.'''

    for tag in tags:
        run_command(['git', 'tag', tag], repository).check_returncode()

    files = {f'changelog.d/topic.{name}.md': '- Change.\n' for name in change_types}
    commit_files(repository, {'other.txt': 'Other', **files})

    result = run_release_script(
        ['version', '--requested', requested_version],
        repository,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected_version


@pytest.mark.parametrize('requested_version', ['0.9', '0.2', '1.0.0', 'v1.0'])
def test_invalid_requested_version(repository: Path,
                                   requested_version: str) -> None:
    '''Versions which are not higher or have the wrong form are rejected.'''

    run_command(['git', 'tag', 'v0.9'], repository).check_returncode()

    result = run_release_script(
        ['version', '--requested', requested_version],
        repository,
    )

    assert result.returncode != 0
    assert f"Version '{requested_version}'" in result.stderr


def test_release_notes(repository: Path) -> None:
    '''Release notes only contain the files added since the latest tag.'''

    ground_truth = (
        '## Breaking changes\n\n- Renamed column.\n\n'
        '## Fixed\n\n- First fix.\n- Second fix.\n'
    )

    run_command(['git', 'tag', 'v0.1'], repository).check_returncode()
    commit_files(repository, {
        'changelog.d/b.fixed.md': '- Second fix.\n',
        'changelog.d/a.fixed.md': '- First fix.\n',
        'changelog.d/column.breaking.md': '- Renamed column.\n',
        'changelog.d/refactoring.internal.md': '- Moved function.\n',
    })

    result = run_release_script(['notes'], repository)

    assert result.stdout == ground_truth


@pytest.mark.parametrize(
    ('files', 'expected_error'),
    [
        ({'doc/guide.rst': 'Text'}, None),
        ({'src/pyH2A/a.py': '', 'changelog.d/a.fixed.md': '- Fix.\n'}, None),
        ({'src/pyH2A/a.py': ''}, 'was changed without adding a file'),
        ({'changelog.d/a.bugfix.md': '- Fix.\n'}, 'is not named'),
        ({'changelog.d/a.fixed.md': 'Fix.\n'}, 'does not start with a list item'),
    ],
    ids = ['documentation', 'valid', 'missing_file', 'unknown_type', 'no_list_item'],
)
def test_check(repository: Path,
               files: dict[str, str],
               expected_error: str | None) -> None:
    '''Check of the changelog files in a pull request.'''

    commit_files(repository, files)

    result = run_release_script(['check', 'HEAD^1'], repository)

    if expected_error is None:
        assert result.returncode == 0, result.stderr
    else:
        assert result.returncode != 0
        assert expected_error in result.stderr
