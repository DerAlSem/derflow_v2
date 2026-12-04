---
id: doc-15
title: Сабагенты и CLAUDE.md — omitClaudeMd у исполнителей
type: other
created_date: '2026-12-04T03:26:59Z'
updated_date: '2026-12-04T03:27:18Z'
---
Какие сабагенты Claude Code получают CLAUDE.md и вводки, и что сделано у исполнителей (DF-69, 04.12.2026, CLI 2.1.332). Замер на стенде `stands/df69` (`claude -p`, пробный CLAUDE.md с маркером).

### Requirement: исполнители не грузят CLAUDE.md

Шапки `python-pro` и `frontend-developer` (`core/agents/*.md`, claude читает их напрямую) ДОЛЖНЫ нести `omitClaudeMd: true`. КОГДА их зовут сабагентом, ТОГДА глобальный и проектный CLAUDE.md в контекст не попадают: маркер проекта у сабагента без поля виден, с полем — «НЕТ»; первый запрос 8.5k против 2.5k токенов на пробном файле (реальный CLAUDE.md ~15 КБ добавит своё). Критики (`system-architect`, `gap-finder`, `ui-ux-designer`) поле НЕ несут: им нужны проектные гочи. Границы исполнителя (не пушить, не трогать `~/.claude`, всё проектное — из ТЗ) стоят в теле агента.

### Requirement: вводка superpowers не доходит до специализированных агентов

За неделю (транскрипты `~/.claude/projects`) список скиллов с superpowers получали только `general-purpose` (30 из 30) и `Explore`; все агенты derflow — ни разу: у них нет инструмента `Skill`. Отдельного рычага не нужно; `general-purpose` на разведку и реализацию не зовётся (`derflow/SKILL.md`).
