---
id: doc-17
title: dispatch-nudge.py — напоминание отдать работу GLM на первой правке
type: other
created_date: '2026-12-10T06:01:28Z'
updated_date: '2026-12-10T06:11:23Z'
---
`core/hooks/dispatch-nudge.py`, PreToolUse `Bash|Write|Edit|NotebookEdit`, только Claude Code (`hosts/claude/settings.json`; живой `~/.claude/settings.json` install.sh не пишет, только сверяет). Стенд: `python3 core/scripts/check-dispatch-nudge.py`, укус `HOOK=/bin/true` — код 1.

### Requirement: одно напоминание на первой правке исходника

Хук ДОЛЖЕН один раз за сессию, не блокируя, назвать оба пути через `dispatch`: реализацию и разведку «только чтение».

#### Scenario: первая правка

КОГДА сессия без запуска `dispatch` впервые пишет файл исходника в git-репозитории (Edit, Write, NotebookEdit или запись через Bash: редирект, `tee`, `sed -i`, `perl -i`, `write_text`, `open(…, 'w')`), ТОГДА в контекст приходит напоминание; повторные правки молчат.

#### Scenario: молчание

КОГДА `dispatch` уже запускался или не найден в PATH, пишет субагент или GLM-сессия, файл не исходник, лежит в `backlog/`, `.claude/handoff/`, `.zstate/`, scratchpad или вне репозитория, в корне `CLAUDE.md` строка «исполнитель: нет», либо цель — нераскрытая переменная, ТОГДА хук молчит.

Упоминание `dispatch` в heredoc или кавычках запуском не считается; `->` и `=>` — не запись.

Не закрывает: `git apply`, `patch`, `cp`, `mv`, запись из запущенной программы и путь, целиком лежащий в переменной.
