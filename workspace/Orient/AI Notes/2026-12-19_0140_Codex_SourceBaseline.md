<!-- @nova: Record the source-only Git audit before compatibility cleanup. -->
# December baseline

The remote master matched 3bdc1c1e55. The local audit found 1,637 pending paths. I staged the 724
source, verification and documentation changes, excluded the 910 archive entries and left three
pre-existing SELF edits unstaged. These must stay outside automatic staging during this work.

## Verified
The staged source scan found no matching secret signatures. Git ignore probes covered Trash, Temp,
caches, virtual environments and temporary suffixes. All 77 previously indexed archive paths
still existed after index-only removal. Runtime testing uses isolated copies and synthetic state.

## Next
Audit compatibility and explicit consumers, record reversible retirements, and build the new offline
guide. Keep the H master and live records untouched. Publish only reviewed changes.
