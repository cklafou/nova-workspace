# @nova: Stable Nova code namespace with explicit legacy import compatibility.
from ._legacy import ALIASES, install
install(ALIASES)
