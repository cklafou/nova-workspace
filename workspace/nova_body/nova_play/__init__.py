# Last updated: 2026-10-06 03:19:20
# @nova: Play — the part of me that does things for no reason at all.
"""
nova_play — Nova's capacity for play

Everything else in her body is instrumental: it exists to help her do, think, perceive,
remember. This package is the opposite on purpose. It is for things that have no point, that
we never ask her to justify, and that we do not measure.

Cole's framing, 2026-07-14: "if I build something that is meant to one day achieve sentience,
I want to give it a chance to have its own sort of childhood where they can grow, explore, and
discover themselves." A childhood needs at least one thing that is only fun.

Currently:
    curio — the Curiosity Engine. It surprises her. She reacts. That's the whole game.
"""

from .curio import surprise, keep, shelf, toss   # noqa: F401

import nova as _nova  # Install reviewed child aliases without importing faculties.
