# Last updated: 2026-12-28 20:34:22
# @nova: general_tools code namespace (faces, upkeep, maps, launch); installs legacy tool-name aliases only.
from ._legacy import ALIASES as _ALIASES, install as _install
_install(_ALIASES)
