---
id: DF-69
title: >-
  Исполнители не грузят глобальный CLAUDE.md и вводки: omitClaudeMd в шапках
  агентов
status: In Progress
assignee:
  - '@main'
created_date: '2026-12-04T03:23:42Z'
updated_date: '2026-12-04T03:27:06Z'
labels: []
dependencies: []
ordinal: 68000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Замер 03.12.2026 (60 транскриптов сабагентов за неделю): глобальный и проектный CLAUDE.md в контексте 57 из 60 (15 КБ, ни одного абзаца для исполнителя), вводка superpowers — 31 из 60, первый запрос медиана 38k токенов. Вывода SessionStart-хуков в сабагентах нет (waiting.py там только текстом из CLAUDE.md). Документация (code.claude.com/docs/en/sub-agents): поле frontmatter агента `omitClaudeMd: true` (v2.1.271+, у нас 2.1.332) стартует сабагента без user/project/local CLAUDE.md; Explore/Plan/web-fetch их и так пропускают; подкаталожные CLAUDE.md и managed policy грузятся. Глобальной настройки нет. Скиллы: поле `skills` лишь предзагружает; запретить вызов — `disallowedTools: Skill`. Не проверено эмпирически: действует ли omitClaudeMd у наших агентов, что с вводкой superpowers.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 На стенде (claude -p, ворктри до/после) сабагент python-pro без omitClaudeMd получает CLAUDE.md, с omitClaudeMd: true — нет; числа первого запроса до и после записаны
- [x] #2 Шапки python-pro и frontend-developer (и решение по критикам system-architect, gap-finder, ui-ux-designer) правятся в источнике hosts/claude/ или core/agents, ./install.sh --check без дрейфа
- [ ] #3 Границы исполнителя (не пушить, не трогать ~/.claude) переживают потерю CLAUDE.md: они в ТЗ оркестратора или в теле агента; RED: оркестратор по-прежнему анонсирует полосу и расщепляет сессию
- [x] #4 Вопрос по вводке superpowers: проверено эмпирически, есть ли способ не грузить её сабагентам; ответ записан
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
04.12.2026 МСК. Стенд stands/df69: с omitClaudeMd маркер проекта у сабагента НЕТ, без — виден; первый запрос 8.5k vs 2.5k (пробный CLAUDE.md). Реальный python-pro из core/agents на стенде: маркера нет, границы из тела агента соблюдает. Шапки python-pro, frontend-developer — omitClaudeMd: true + абзац границ в теле; критики без поля (им нужны проектные гочи). install.sh --check чист. AC4: за неделю skill_listing (superpowers) получали только general-purpose и Explore, агенты derflow — 0 (нет инструмента Skill); рычаг не нужен. AC3 частично: границы в теле проверены; RED роутера не гонялся — контекст оркестратора правкой не затронут (НЕ проверено на живой сессии).
<!-- SECTION:NOTES:END -->
