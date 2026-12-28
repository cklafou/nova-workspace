# Last updated: 2026-12-29 07:37:17
# @nova: general_tools code namespace (faces, upkeep, maps, launch); installs legacy tool-name aliases only.
from ._legacy import ALIASES as _ALIASES, install as _install
_install(_ALIASES)
