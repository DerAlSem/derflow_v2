---
id: doc-19
title: Backlog 2.0.0 — что изменилось и чем это отвечено
created_date: '2026-12-19T14:34:22Z'
---
Источник: DF-76, 19.12.2026. Версию не закрепляем; после каждого брю-апгрейда сверять этот перечень.

## Что сломалось или изменилось

- `backlog init`: убраны `--integration-mode` и `--agent-instructions`. AGENTS.md создаётся всегда, CLAUDE.md обновляется, если есть. Затронуты: `bl-wake-bite.sh`, `close-bite.sh`, `test-bl-lock-live.sh`, `docflow/setup.md`.
- `backlog doc update` → `backlog doc edit`. Затронуты: `close-bite.sh`, `bl-migrate.py`.
- Файл доки называется по заголовку: `backlog/docs/<заголовок>.md`, а не `doc-N - <заголовок>.md`; ID лежит во frontmatter. Затронут `close-bite.sh` (путь доки в фикстуре).
- `task edit -a ""` отказывает: снять исполнителя — `--clear-assignees`. Если исполнитель назначен, замена и снятие просят подтверждения `--take-over <ревизия>` (ревизия — в тексте отказа). `bl-lock.sh drop` подтверждает сам; `take` при отказе откатывает замок и выходит с кодом 4. Дашборд docflow-kanban делает так же.
- `task edit -s Done` отказывает при неотмеченных AC (нужен `--check-ac` или `--force`).
- `task list` по умолчанию включает задачи других веток и ворктри; мутация такой задачи отказывает («exists only on branch X»). Оверлей DK-13 в docflow-kanban от этого перестал работать (DK-66).
- `backlog instructions` печатает человеческие гайды; агентский вход — `backlog agent-instructions [task-creation|task-execution|task-finalization]`.
- Любая команда `backlog` в репо сама переписывает блок инструкций в CLAUDE.md/AGENTS.md (версия 2.0.0, короткий блок). Репо грязнеют без правки; боевую разведку вести на копии/ворктри.
- Новое: `doctor`, `cleanup`, `statistics`, `workspace`/`--project`, `doc search --plain`.

## Что не менялось
- `task create -a ""` проходит; `task view/list --json` совместимы с `bl-wake.py` (`bl-wake-bite.sh` 91/0).
- `bl-done.sh` и `bl-close.sh` останавливаются на упавшей команде backlog: `set -euo pipefail`, код возврата `backlog` при отказе — 1.
