from importlib.metadata import version

from pyH2A.Utilities.logger import configure_logging

__version__ = version('pyH2A')

configure_logging()
