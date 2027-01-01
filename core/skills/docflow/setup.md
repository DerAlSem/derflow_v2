# docflow — подключение репозитория

Однократно, из корня репозитория, все сессии закрыты.

1. Backlog.md: `brew install backlog-md` (или `npm i -g backlog.md`).
   Версию не закрепляем (решение 19.12.2026): после обновления сверь блок инструкций и скрипты (DF-76).
2. `backlog init "<Имя>" --defaults --task-prefix <px>`
3. В `backlog/config.yml`:
   `statuses: ["Backlog", "To Do", "In Progress", "Done"]`
4. В проектный `.claude/settings.json` → `hooks.SessionStart`:
   `python3 ~/.claude/scripts/bl-wake.py` (timeout 5). ztui проектный слой
   хуков не читает: там та же команда стоит глобально —
   `~/.zcode/cli/config.json` → `hooks.events.SessionStart`; её держит
   `./install.sh` из `~/dev/derflow` (эталон `hosts/zcode/hooks.json`), руками
   файл не править.
5. В проектный `CLAUDE.md`: «Задачи этого репо ведутся через docflow с
   <дата>». Блок Backlog.md, который вписал `init`, оставь как есть.
6. Сверь `backlog board`, закоммить `backlog/`.

## С нуля — новый проект

Закрывать сессии не нужно. Пустой каталог:
`git init`, затем шаги 1–5 выше (в 5 — «ведутся через docflow с
первого дня»). Remote ещё нет — `backlog init` предупредит про
`remoteOperations`; это не ошибка, пройдёт с `git remote add`. Первый
коммит — `backlog/` и `CLAUDE.md`, потом брейншторм и задачи через docflow.
