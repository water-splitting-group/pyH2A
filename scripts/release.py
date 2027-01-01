'''Determine version and release notes from the files in `changelog.d/`.

Used by the GitHub workflows. It only needs the standard library, so that it
runs without installing pyH2A. The rules are described in
`changelog.d/README.md`.
'''

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

CHANGELOG_FOLDER = 'changelog.d'
PACKAGE_FOLDER = 'src/pyH2A'

# File types and their headings in the release notes, in this order.
RELEASE_TYPES = {
    'breaking': 'Breaking changes',
    'added': 'Added',
    'changed': 'Changed',
    'fixed': 'Fixed',
    'removed': 'Removed',
}

# Changes without any effect for users: no release and no release notes.
INTERNAL_TYPE = 'internal'


def run_git(*arguments: str) -> list[str]:
    '''Run a git command in the current folder.

    Parameters
    ----------
    *arguments : str
        Arguments of the git command.

    Returns
    -------
    lines : list of str
        Lines of the output.
    '''

    result = subprocess.run(
        ['git', *arguments],
        check = True,
        stdout = subprocess.PIPE,
        text = True,
    )

    return result.stdout.splitlines()


def parse_version(version: str) -> tuple[int, int]:
    '''Convert a version to numbers, which can be compared.

    Parameters
    ----------
    version : str
        Version with two numbers.

    Returns
    -------
    numbers : tuple of int
        Major and minor version.

    Raises
    ------
    ValueError
        If the version does not consist of two numbers.

    Examples
    --------
    >>> parse_version('1.10')
    (1, 10)
    '''

    match = re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version)

    if match is None:
        raise ValueError(f"Version '{version}' does not have the form 'MAJOR.MINOR'.")

    return int(match.group(1)), int(match.group(2))


def get_latest_version() -> str | None:
    '''Get the version of the latest tag which is contained in this commit.

    Returns
    -------
    version : str or None
        Version without the leading `v`, or None before the first release.
    '''

    tags = run_git('tag', '--merged', 'HEAD', '--list', 'v[0-9]*')

    if not tags:
        return None

    versions = [tag[1:] for tag in tags]

    return max(versions, key = parse_version)


def list_added_files(reference: str | None) -> list[Path]:
    '''List the changelog files which were added since a git reference.

    Parameters
    ----------
    reference : str or None
        Commit or tag. If None, all changelog files are listed.

    Returns
    -------
    files : list of Path
        Changelog files in alphabetical order.
    '''

    if reference is None:
        names = run_git('ls-files', CHANGELOG_FOLDER)
    else:
        names = run_git(
            'diff',
            '--no-renames',
            '--diff-filter=A',
            '--name-only',
            reference,
            'HEAD',
            '--',
            CHANGELOG_FOLDER,
        )

    files = [Path(name) for name in names]

    return sorted(file for file in files if file.name != 'README.md')


def get_type(file: Path) -> str:
    '''Get the type of change from the name of a changelog file.

    Parameters
    ----------
    file : Path
        Path of the changelog file.

    Returns
    -------
    change_type : str
        Type of change.

    Raises
    ------
    ValueError
        If the name does not have the form `<topic>.<type>.md`.

    Examples
    --------
    >>> get_type(Path('changelog.d/npv-warning-limit.fixed.md'))
    'fixed'
    '''

    allowed_types = [*RELEASE_TYPES, INTERNAL_TYPE]
    name_parts = file.name.rsplit('.', 2)

    if len(name_parts) != 3 or name_parts[1] not in allowed_types or name_parts[2] != 'md':
        raise ValueError(
            f"'{file}' is not named '<topic>.<type>.md' with one of the types {allowed_types}."
        )

    return name_parts[1]


def calculate_next_version(latest_version: str,
                           change_types: set[str]) -> str | None:
    '''Calculate the version of the next release.

    Parameters
    ----------
    latest_version : str
        Version of the latest release.
    change_types : set of str
        Types of the changes since the latest release.

    Returns
    -------
    next_version : str or None
        Next version, or None if there is nothing to release.

    Notes
    -----
    Before version 1.0, breaking changes also raise the second number.

    Examples
    --------
    >>> calculate_next_version('1.4', {'fixed', 'breaking'})
    '2.0'
    >>> calculate_next_version('0.4', {'fixed', 'breaking'})
    '0.5'
    '''

    if change_types <= {INTERNAL_TYPE}:
        return None

    major, minor = parse_version(latest_version)

    if major > 0 and 'breaking' in change_types:
        return f'{major + 1}.0'

    return f'{major}.{minor + 1}'


def determine_version(requested_version: str) -> str | None:
    '''Determine the version to release from this commit.

    Parameters
    ----------
    requested_version : str
        Version which was entered manually. If empty, the version is
        calculated from the changelog files.

    Returns
    -------
    version : str or None
        Version, or None if there is nothing to release.

    Raises
    ------
    ValueError
        If the requested version is not higher than the latest version.
    '''

    latest_version = get_latest_version()

    if requested_version:
        requested_numbers = parse_version(requested_version)

        if latest_version is not None and requested_numbers <= parse_version(latest_version):
            raise ValueError(
                f"Version '{requested_version}' is not higher than '{latest_version}'."
            )

        return requested_version

    # The first release is always started manually.
    if latest_version is None:
        return None

    added_files = list_added_files(f'v{latest_version}')
    change_types = {get_type(file) for file in added_files}

    return calculate_next_version(latest_version, change_types)


def create_release_notes() -> str:
    '''Combine the changelog files since the latest release.

    Returns
    -------
    release_notes : str
        Markdown text with one section for each type of change.
    '''

    latest_version = get_latest_version()
    reference = None

    if latest_version is not None:
        reference = f'v{latest_version}'

    added_files = list_added_files(reference)
    sections = []

    for change_type, heading in RELEASE_TYPES.items():
        entries = [
            file.read_text(encoding = 'utf-8').strip()
            for file in added_files
            if get_type(file) == change_type
        ]

        if entries:
            sections.append('\n'.join([f'## {heading}\n', *entries]))

    return '\n\n'.join(sections)


def check_changelog(reference: str) -> None:
    '''Check that a change of the package comes with a changelog file.

    Parameters
    ----------
    reference : str
        Commit to compare with, usually the target branch.

    Raises
    ------
    ValueError
        If the file is missing, has an invalid name or contains no list item.
    '''

    added_files = list_added_files(reference)

    for file in added_files:
        get_type(file)

        if not file.read_text(encoding = 'utf-8').startswith('- '):
            raise ValueError(f"'{file}' does not start with a list item ('- ').")

    package_changes = run_git('diff', '--name-only', reference, 'HEAD', '--', PACKAGE_FOLDER)

    if package_changes and not added_files:
        raise ValueError(
            f"'{PACKAGE_FOLDER}' was changed without adding a file to '{CHANGELOG_FOLDER}'. "
            f"See '{CHANGELOG_FOLDER}/README.md'."
        )


def main() -> None:
    '''Run the command which is given in the command line.'''

    parser = argparse.ArgumentParser(description = __doc__)
    commands = parser.add_subparsers(dest = 'command', required = True)

    check_parser = commands.add_parser('check', help = 'check the changelog files of a change')
    check_parser.add_argument('reference', help = 'commit to compare with')

    version_parser = commands.add_parser('version', help = 'print the version to release, if any')
    version_parser.add_argument('--requested', default = '', help = 'version entered manually')

    commands.add_parser('notes', help = 'print the release notes')

    arguments = parser.parse_args()

    if arguments.command == 'check':
        check_changelog(arguments.reference)

    if arguments.command == 'version':
        print(determine_version(arguments.requested) or '')

    if arguments.command == 'notes':
        print(create_release_notes())


if __name__ == '__main__':
    main()
