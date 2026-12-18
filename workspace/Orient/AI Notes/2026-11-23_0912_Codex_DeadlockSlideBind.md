<!-- @nova: Record the Deadlock Left Alt slide bind setup and its verification. -->
# Deadlock Left Alt slide bind

**Summary** — Configured Left Alt to issue Dash and Crouch through Deadlock's own console binding.

## Did

- Installed a single macro in the Steam game's `game/citadel/cfg/autoexec.cfg`. Key-down invokes `+in_innate1` and `+duck`. Key-up releases both.

## Verified

- The console accepted the bind, and a fresh launch log confirmed that `autoexec.cfg` loaded and registered Left Alt as scancode 226.
- Deadlock closed when loading the Sandbox map directly. The desktop tool reported user input when testing Left Alt in the Hideout, so movement verification remains open.
