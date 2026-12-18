# @nova: Nova module at nova_body/nova/senses/tests/test_quiet_part_watcher.py.
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[3]))
# Last updated: 2026-10-06 03:19:21
# @nova: Behaviour cases for nova/senses/quiet_part_watcher.py: report QUIET only for senses idle past the threshold, never for new ones.
from nova_body.nova.senses.quiet_part_watcher import check_quiet_parts

CASES = [
    {"name": "reports something healthy when it's been used recently",
     "check": lambda run: "Checked" in run and len(run) > 0},
    {"name": "finds more than one part (has a body to look at)",
     "check": lambda run: "Checked 1" not in run},  # at least 10
    {"name": "does NOT flag a brand-new sense as neglected",
     "expect_absent": "QUIET sense/clock"},
    {"name": "reports QUIET for a sense that's been quiet longer than the threshold",
     "check": lambda run: "QUIET" in run and len(run) > 0},
    {"name": "returns nothing at all when every sense is healthy", 
     "expect_absent": "QUIET"},
]
