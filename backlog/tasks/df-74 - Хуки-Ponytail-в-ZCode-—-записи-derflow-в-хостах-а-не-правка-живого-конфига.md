---
id: DF-74
title: Хуки Ponytail в ZCode — записи derflow в хостах, а не правка живого конфига
status: In Progress
assignee:
  - '@df74-ponytail'
created_date: '2026-12-10T09:50:35Z'
updated_date: '2026-12-10T10:03:48Z'
labels: []
dependencies: []
ordinal: 77000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Режим Ponytail в ZCode всегда включён с 10.12.2026: три записи стоят в живом `~/.zcode/cli/config.json` руками прежней сессии (её контекст закрыт, состояние — `.claude/handoff/ponytail-to-hosts.md`). Для `install.sh` эти записи чужие: `--check` их не видит, переписанный CLI файл или новая машина их теряют, `install.sh` не снимет. Владелец 10.12.2026: «Переносим.» — эталон в `hosts/zcode/hooks.json`, скрипты в `hosts/zcode/hooks/`, раскладка через `install.sh`; цену правил (3,3 КБ текста) ему не предъявлять.

Как устроено (проверено по исходникам ZCode 0.18.x, разбор — хендофф derharness `z-ponytail-always-on.md`, «Почему так»):

- События SubagentStart в ZCode нет, в дочерней сессии хуки не запускаются. Правила уходят сабагенту через `PreToolUse` с matcher `Agent|Task`: хук возвращает `hookSpecificOutput.updatedInput` с дописанным промптом.
- Хуки плагина в ZCode печатают текст, а CLI читает из stdout хука только JSON. С `PLUGIN_DATA` в окружении хук идёт по ветке Codex и печатает JSON схеме ZCode; при `PLUGIN_DATA=$HOME/.claude` состояние уровня общее с Claude Code (`~/.claude/.ponytail-active`, `~/.claude/ponytail-modes/`).
- Скрипты плагина лежат в клоне маркетплейса `~/.zcode/cli/plugins/marketplaces/ponytail/hooks/`: путь стабильный, путь в кэше носит версию.
- Запись derflow — команда с токеном под `~/.claude/scripts/`, `~/.claude/hooks/` или `~/.zcode/hooks/` (`core/scripts/zcode-hooks.py`, `is_derflow`); токен с кавычкой перед `$HOME` записью derflow не считается.
- Хуки вне схемы CLI (семь событий, в слоте только `matcher` и `hooks`) заставляют CLI прочесть весь конфиг пустым — без хуков и плагинов, во всех сессиях.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 `hosts/zcode/hooks.json` несёт три записи Ponytail с командами через `$HOME/.zcode/hooks/`: SessionStart — отдельный слот `startup|resume|clear|compact`, UserPromptSubmit — общий слот без matcher, PreToolUse — отдельный слот `Agent|Task`.
- [ ] #2 `core/scripts/ponytail-bite.sh` гоняет команды эталона дословно во временном состоянии: 0 провалов; красный на пустых скриптах и на мутанте эталона (запись SessionStart подмешана в слот derflow).
- [ ] #3 `core/scripts/zcode-hooks-bite.sh` зелёный: ✅ 43 ❌ 0 (на `main` был красный с DF-71: ✅ 41 ❌ 2).
- [ ] #4 Живой `~/.zcode/cli/config.json`: `zcode-hooks.py --check` даёт 0, на каждом из трёх событий ровно одна запись Ponytail, записей с путём маркетплейса или `~/.config/ponytail/zcode` нет.
- [ ] #5 `./install.sh --check` — дрейфа нет; `zcode.cjs plugins list` перечисляет плагины (CLI прочёл конфиг после правки).
- [ ] #6 Always-on жив и после переноса: команды живого конфига, прогнанные с входом события, печатают JSON с правилами; после вызова сабагента в журнале дня есть запуск хука с matcher `Agent|Task`.
- [ ] #7 Прежние файлы сняты: `~/.config/ponytail/zcode/`, `~/.claude/tmp/ponytail-hooks-add.py`, `~/.claude/tmp/ponytail-smoke.sh`.
- [ ] #8 doc-4 описывает записи Ponytail: требование и сценарии.
- [ ] #9 Память derharness `ponytail-in-zcode.md` ведёт по новым путям.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Ворктри `stands/df74`, задача, замок.
2. `hosts/zcode/hooks/`: две обёртки (`ponytail-activate.js`, `ponytail-mode-tracker.js`) и адаптер `ponytail-subagent.js` (переносится как есть).
3. `hosts/zcode/hooks.json`: три записи.
4. Стенды: `ponytail-bite.sh` (smoke по командам эталона, контроль мутантом), `zcode-hooks-bite.sh` (укусы на записи Ponytail, мутант).
5. doc-4: требование про записи Ponytail.
6. Влить в main (ff из корня). Живой конфиг: разовым скриптом заменить команды трёх записей на команды эталона — сторож на ещё не подменённом файле, копия прежнего рядом; сразу `./install.sh --only zcode`; `--check` = 0; `plugins list`. Соседние derflow-записи не ставить: тот же хук сработал бы дважды.
7. Снять старое (`~/.config/ponytail/zcode/`, два скрипта в `~/.claude/tmp/`), переписать память derharness, закрыть задачу.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
10.12.2026 13:03 МСК — сессия 1 расщеплена по счётчику контекста (173k) на чистой границе; продолжение — хендофф `.claude/handoff/ponytail-to-hosts-2.md` в ворктри `stands/df74`, живая машина не тронута.

Факты always-on (до переноса, по старым записям): сессия, начатая после 12:02, получила «PONYTAIL MODE ACTIVE — level: full» в SessionStart; после вызова сабагента в журнале дня одна строка `hook.run.allowed` с `matcher":"Agent|Task`, sessionId той же сессии.

Найдено: `zcode-hooks-bite.sh` красный на `main` с DF-71 (04.12.2026) — ✅ 41 ❌ 2 против 43/0 в шапке: фикстуре `foreign` нужен второй слот PreToolUse, а DF-71 сняла слот `Skill|Bash|Task|Agent`. Слот `Agent|Task` его вернул; с новым эталоном ✅ 43 ❌ 0. Правки стенда: счёт «нет» 13 → 16; проба «install привёл matcher» сравнивает с эталоном без порядка слотов — `build()` восстановленный слот ставит в конец события, это его контракт. Мутанты хелпера: «--check молчит о недостающей» ✅ 32 ❌ 11, «install не правит hooks» ✅ 34 ❌ 9 — обе правленные пробы красны.

Ограничение стенда: `ponytail-bite.sh` не ловит адаптер с `process.stdout.write` вместо `fs.writeSync(1, …)` — мутант зелёный (25/0, один прогон): гонка записи в канал (#1043 Ponytail) в стенде не проявилась. Запрет держит комментарий адаптера, не стенд.
<!-- SECTION:NOTES:END -->
