# derflow — канон процесса разработки для всех сред

Задачи этого репо ведутся через docflow с первого дня (09.11.2026).

**Раскладка.** `core/` — канон: скиллы derflow и docflow, scripts, hooks,
schemas, агенты, входной файл `core/AGENTS.md` со слотами. `hosts/<среда>/` —
только то, чем среда правда отличается (claude, zcode, opencode). `skills/` —
скиллы-спутники (ru-text, copywriting, explore-code…). `tools/build.py` собирает
`hosts/*/generated`, `install.sh` раскладывает симлинки в `~/.claude`,
`~/.zcode`, `~/.config/opencode`.

**Правка действует сразу:** живые среды смотрят в этот чекаут. Правка
`core/AGENTS.md`, `hosts/*/slots` или шапок агентов — после `./install.sh`
(иначе `--check` покажет отставший generated). Коммить вместе с generated.

**Записи zcode-хуков ведёт `install.sh`:** эталон — `hosts/zcode/hooks.json`.
Новый хук ztui — сначала эталон, потом `./install.sh`. Живой
`~/.zcode/cli/config.json` руками не править: ручную запись derflow следующий
`./install.sh` снимет или приведёт к эталону.

**Параллельный репо — ворктри не изолирует.** Репозиторий правят несколько
сессий разом (наблюдалось шесть), сессия к сестринским слепа. «Правит
параллельная сессия» — факт, а не вывод из грязного дерева: проверь
`ps -axo pid,etime,command | grep claude` и каталог каждой —
`lsof -a -d cwd -p <pid>`. Сессии из других репо тоже могут писать сюда; грязь
старше суток по `stat` — хвост, а не чужая правка. Входной файл и агенты сред —
сборка: `~/.claude/CLAUDE.md` и `~/.zcode/AGENTS.md` руками не правь, `install.sh
--check` покажет ручную правку как дрейф. Скиллы и хуки читаются из живого
чекаута, копия в ворктри не действует до мержа: чужую главу затрёшь молча, а
конфликта git не будет — поэтому read-modify-write по точному якорю, который
ты только что прочитал, и никогда перезапись файла целиком. Коммить мелко,
пушить сразу, `git status` до и после. Стенд RED для правки
роутера — ворктри + `./install.sh --claude-dir <стенд> --only claude` из него,
`CLAUDE_CONFIG_DIR=<стенд>`.
Стенды живут в `stands/` (вне git по белому списку): `stands/red` — ворктри
RED-стенда от 29.10 (`git worktree`), `stands/red-out*` — его выводы.

**Влитие ветки в `main` (DF-62, решение владельца 03.12.2026).** `land.sh` и
маркера `.claude/readonly-root` у derflow нет и не будет: сторож
`main-tree-guard.py` здесь молчит нарочно. Норма — ручной fast-forward из корня:
`git merge --ff-only <sha>` (ветка сперва ребейзнута на `main`; не
fast-forward — не лить, ребейзить заново), `git status` до и после, пуш — по
слову владельца. Стартовый хук называет корень «только для чтения» лишь у репо
с маркером; у derflow он велит проверить параллельные сессии.

**Публичный репо** (`derflow_v2`): в `hosts/` ни ключей, ни хостов — скрипты
читают ключи из конфигов сред при запуске.

**Девять скиллов Claude Sync в ZCode выключены владельцем нарочно** — его
решение 24.11.2026: morning, xlsx, pdf, import-memory, docs, skill-creator,
pptx, google-workspace, docx в `~/.zcode/skills` не лежат, и `install.sh` их не
раскладывает. Ссылки на них не восстанавливать, на текущий бакет не переводить
и в `install.sh` не добавлять: это не поломка. Включает только владелец —
руками, по своей прямой просьбе. Для Claude Code скиллы живы в
`~/.claude/skills/synced/<бакет>/`, их не трогать. Как устроено — doc-4.


<!-- BACKLOG.MD GUIDELINES START -->
<!-- backlog.md-instructions-version: 1.55.3 -->
<CRITICAL_INSTRUCTION>

## Backlog.md Workflow

This project uses Backlog.md for task and project management.

**At the beginning of each conversation in this project, run `backlog instructions overview` before answering or taking action. Re-read it only if you have not read it yet in the current conversation.**

Use the overview to decide whether to search, read, create, or update Backlog tasks.

Before task lifecycle actions, read the matching detailed guide:
- `backlog instructions task-creation` before creating or splitting tasks
- `backlog instructions task-execution` before planning, changing status or assignee, adding a plan or implementation notes, or implementing task work
- `backlog instructions task-finalization` before checking acceptance criteria, writing final summaries, or moving tasks to terminal statuses

Use `backlog <command> --help` before running unfamiliar commands. Help shows options, fields, and examples.

Do not edit Backlog task, draft, document, decision, or milestone markdown files directly. Use the `backlog` CLI so metadata, relationships, and history stay consistent.

</CRITICAL_INSTRUCTION>
<!-- BACKLOG.MD GUIDELINES END -->
