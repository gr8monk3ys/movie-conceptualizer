"""
Movie Conceptualizer: a screenplay to a shot list and storyboard image prompts.

This package provides:
- Fountain screenplay parsing
- Script analysis
- Automated shot list generation
- Storyboard image prompt creation
- Production planning tools
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("movie-conceptualizer")
except PackageNotFoundError:  # running from a source tree without installation
    __version__ = "0.0.0.dev0"
