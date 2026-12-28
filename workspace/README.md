<!-- @nova: Point readers to Nova purpose, current task navigation and canonical Orient documentation. -->
# Project Nova
_Last updated: 2026-12-28 21:32:55_

Nova is Cole's companion and development partner, built toward increasing autonomy and
ownership of her environment. Her broad host and VM access is intentional.

**On the host PC**, open `00 - Start Here` in the project root. Its Explorer shortcuts open the original files. For the art and rig, pick **01 - Avatar - current files**. Paths below start in `workspace/` and also work without the shortcuts.

## Choose a starting point

| I want to… | Start here |
| --- | --- |
| Open the control desk | [Observatory.cmd](Observatory.cmd) opens Observatory. Atlas shows how calls connect. Files opens live source. |
| Launch Nova | [NovaStart.cmd](NovaStart.cmd) runs the normal startup. [NovaChatOnly.cmd](NovaChatOnly.cmd) starts the chat service. |
| Understand a reply or a decision | [Find it fast](Orient/README.md#find-it-fast) covers replies, memory, Witness, chat, computer commands and voice. |
| Work on Nova herself | [nova_body/nova](nova_body/nova/) holds the current code. Start in [thinking](nova_body/nova/thinking/) for decisions or [acting/computer](nova_body/nova/acting/computer/) for computer control. |
| Change a window or the collaboration room | [general_tools/faces](general_tools/faces/) holds [Observatory](general_tools/faces/observatory/), [NovaChat](general_tools/faces/nova_chat/), [collaboration](general_tools/faces/nova_collaboration/) and voice. |
| Change startup, documentation or sync | [launch](general_tools/launch/) starts services. [maps](general_tools/maps/) generates project documentation. [upkeep](general_tools/upkeep/) handles sync, updates and maintenance. |
| Check a change | [Core tests](nova_body/tests/) exercise Nova's behavior. [Chat tests](general_tools/faces/nova_chat/tests/) check the service. Observatory's tests live beside its code. |
| Work on the avatar | Open `nova_body/SELF/Avatar/Live2D/README.md` locally. `00 - Current` points to the editable files and demo. Prior versions live under `nova_body/SELF/Avatar/Archive/`. |
| Pick up a previous session | [Orient](Orient/README.md) has the current architecture and file index. [AI Notes](Orient/AI%20Notes/) records decisions and open work by date. |

## Working folders

The migration is in place. Old paths can forward imports or hold installed environments and live data. Check the [migration manifest](Orient/MIGRATION_MANIFEST.md) before retiring them. Orient refreshes while NovaChat runs or with `python general_tools/maps/architecture_map/orient.py`. Older test receipts live in `Temp/Archive/`.

`nova_body/` owns Nova's faculties, identity (`SELF/`), memory, logs, task board, configuration,
KoELS manifests, semantic store and authored shelf. `general_tools/` holds detachable interfaces
and developer tools. The model provider and external applications remain explicit dependencies.

Launch with `NovaStart.cmd`. Prefer the launcher's graceful shutdown endpoint before moving
state: POST `http://127.0.0.1:8799/api/shutdown`. Check loaded source through `/api/version`
and verify real artifacts and receipts before attributing behavior to the model.

Preserve Nova's personal records. Quarantine retired files under `_admin/Trash/` with original
paths, collision checks and `WHY.md`. Cole grants authorized coding agents access to related directories, including `models/`; use targeted
listings, metadata, headers or checksums instead of broad model-binary reads. This follows Orient
and is distinct from the model-directory restrictions enforced on Nova's own tools.
