'''Logging of pyH2A: console output, log of a run and warnings of repeated evaluations.

Modules use the standard logger `logging.getLogger(__name__)`. Warnings about
an input give its location as `extra = {'location': 'Table > Row > Column'}`.
Messages with `extra = {'console_only': True}` are not added to the log of a
run.
'''

from __future__ import annotations

import logging
import sys
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass

PACKAGE_LOGGER = logging.getLogger('pyH2A')


@dataclass
class Repeated_Warning:
    '''Warning which was logged one or several times.

    Only plain data is stored, so that it can be returned by a worker
    process.

    Attributes
    ----------
    logger_name : str
        Name of the logger.
    message : str
        Message of the first occurrence.
    location : str or None
        Location of the input which caused the warning.
    count : int
        Number of occurrences.
    '''

    logger_name: str
    message: str
    location: str | None
    count: int


class Console_Handler(logging.Handler):
    '''Handler which prints messages to the current standard output.

    `sys.stdout` is looked up for every message, so that redirecting it
    also works after pyH2A was imported.
    '''

    def emit(self, record: logging.LogRecord) -> None:
        '''Print a message, starting with "Warning: " for warnings.

        Parameters
        ----------
        record : logging.LogRecord
            Message to be printed.
        '''

        message = record.getMessage()
        count = getattr(record, 'count', 1)

        if record.levelno >= logging.WARNING:
            message = f'Warning: {message}'

        if count > 1:
            message = f'{message} ({count} times)'

        sys.stdout.write(f'{message}\n')


class Log_Handler(logging.Handler):
    '''Handler which collects messages for the output file.

    Attributes
    ----------
    entries : list of dict
        Time since the first message in seconds, level, source and text
        of each message, and its location and count if available.
    '''

    def __init__(self) -> None:
        super().__init__()
        self.entries = []
        self.start = None

    def emit(self, record: logging.LogRecord) -> None:
        '''Add a message to the log.

        Parameters
        ----------
        record : logging.LogRecord
            Message to be added.
        '''

        if getattr(record, 'console_only', False):
            return

        if self.start is None:
            self.start = record.created

        entry = {
            'time_s': round(record.created - self.start, 4),
            'level': record.levelname,
            'source': record.name.split('.')[-1],
            'message': record.getMessage(),
        }

        for name in ('location', 'count'):
            value = getattr(record, name, None)

            if value is not None:
                entry[name] = value

        self.entries.append(entry)


class Repeated_Warning_Handler(logging.Handler):
    '''Handler which counts repeated warnings instead of printing them.

    Attributes
    ----------
    warnings : dict
        `Repeated_Warning` for each logger, message template and
        location.
    '''

    def __init__(self) -> None:
        super().__init__()
        self.warnings = {}

    def emit(self, record: logging.LogRecord) -> None:
        '''Count a warning.

        Warnings are the same if their message template (without the
        inserted values) and their location are the same.

        Parameters
        ----------
        record : logging.LogRecord
            Warning to be counted.
        '''

        location = getattr(record, 'location', None)
        count = getattr(record, 'count', None) or 1
        key = (record.name, record.msg, location)

        if key in self.warnings:
            self.warnings[key].count += count
            return

        self.warnings[key] = Repeated_Warning(
            record.name,
            record.getMessage(),
            location,
            count,
        )


CONSOLE_HANDLER = Console_Handler(level = logging.INFO)


def configure_logging() -> None:
    '''Print the messages of pyH2A to the console.

    It is called when pyH2A is imported.
    '''

    PACKAGE_LOGGER.setLevel(logging.DEBUG)
    PACKAGE_LOGGER.addHandler(CONSOLE_HANDLER)


@contextmanager
def record_log(show_details: bool) -> Iterator[list[dict]]:
    '''Collect all messages which are logged within a `with` block.

    Parameters
    ----------
    show_details : bool
        Flag to control if detailed messages are also printed to the
        console.

    Yields
    ------
    entries : list of dict
        Collected messages, see `Log_Handler`.

    Examples
    --------
    >>> with record_log(show_details = False) as entries:
    ...     logging.getLogger('pyH2A.Example').warning('Value is negative')
    Warning: Value is negative
    >>> entries
    [{'time_s': 0.0, 'level': 'WARNING', 'source': 'Example', 'message': 'Value is negative'}]
    '''

    handler = Log_Handler()
    console_level = CONSOLE_HANDLER.level
    PACKAGE_LOGGER.addHandler(handler)

    if show_details:
        CONSOLE_HANDLER.setLevel(logging.DEBUG)

    try:
        yield handler.entries
    finally:
        PACKAGE_LOGGER.removeHandler(handler)
        CONSOLE_HANDLER.setLevel(console_level)


@contextmanager
def collect_warnings() -> Iterator[dict]:
    '''Count warnings within a `with` block instead of logging them.

    Messages with a lower level are discarded. It is used for repeated
    evaluations of the model.

    Yields
    ------
    warnings : dict
        Collected warnings, see `Repeated_Warning_Handler`.
    '''

    handler = Repeated_Warning_Handler()
    previous_handlers = PACKAGE_LOGGER.handlers
    previous_level = PACKAGE_LOGGER.level
    previous_propagation = PACKAGE_LOGGER.propagate

    PACKAGE_LOGGER.handlers = [handler]
    PACKAGE_LOGGER.propagate = False
    PACKAGE_LOGGER.setLevel(logging.WARNING)

    try:
        yield handler.warnings
    finally:
        PACKAGE_LOGGER.handlers = previous_handlers
        PACKAGE_LOGGER.propagate = previous_propagation
        PACKAGE_LOGGER.setLevel(previous_level)


@contextmanager
def summarize_warnings() -> Iterator[None]:
    '''Log each warning within a `with` block once, with its count.

    The warnings are logged at the end of the block, also if it raises
    an error.
    '''

    warnings = {}

    try:
        with collect_warnings() as warnings:
            yield
    finally:
        log_warnings([warnings])


def log_warnings(collections: Iterable[dict]) -> None:
    '''Log collected warnings, for example from several worker processes.

    Parameters
    ----------
    collections : iterable of dict
        Warnings collected by `collect_warnings()`. The counts of the
        same warning are added up.
    '''

    merged_warnings = {}

    for warnings in collections:
        for key, warning in warnings.items():
            if key in merged_warnings:
                merged_warnings[key].count += warning.count
            else:
                merged_warnings[key] = warning

    for warning in merged_warnings.values():
        logging.getLogger(warning.logger_name).warning(
            warning.message,
            extra = {'location': warning.location, 'count': warning.count},
        )
