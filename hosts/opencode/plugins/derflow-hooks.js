// Обёртка derflow-хуков (живут в ~/.claude/hooks и ~/.claude/scripts, контракт —
// Claude Code settings.json) под OpenCode promise-plugin API.
//
// Контракт (packages/plugin/src/promise/plugin.ts; имена хуков и событий
// сверены по бинарю v2.3.2, 23.11.2026): default-экспорт
// { id, setup: (ctx) => Promise<Cleanup|void> }. Хуки навешиваются доменами:
//   session.hook("prompt")     → wake-дельта отложки первым промптом сессии;
//                                git-статус и канон-дрифт — только в лог;
// Постулаты: setup обязан завершиться (вечный for-await по событиям живёт в
// фоновой задаче, cleanup её гасит); ни один вызов скрипта не имеет права
// уронить или подвесить сессию опенкода.
// Картинки промпта плагин не трогает: модель сессии читает их сама (модальности
// описаны в ~/.config/opencode/opencode.json). Внешней транскрипции и подмены
// image-частей здесь нет намеренно: на видящей модели они подменяли бы её
// собственное зрение.

import { appendFile } from "node:fs/promises"

const PROBE = "/tmp/derflow-plugin-probe.log"
const dbg = (msg) =>
  appendFile(PROBE, `${new Date().toISOString()} ${msg}\n`).catch(() => {})
const HOME = process.env.HOME

// Запуск внешнего скрипта с жёстким таймаутом: ни один хук не висит дольше.
const run = async (script, payload, timeoutMs = 15000) => {
  try {
    const proc = Bun.spawn(["bash", "-c", script], {
      stdin: payload === undefined ? "ignore" : new Response(payload).body,
      stdout: "pipe",
      stderr: "pipe",
    })
    const timer = setTimeout(() => proc.kill(), timeoutMs)
    try {
      // kill() бьёт только bash: дочерний процесс (напр. python) может остаться
      // живым и держать stdout-пайп — чтение тогда не разрешится само. Гонка
      // с грейсом 2 с не даёт хуку висеть дольше бюджета (консультация opus 07.10).
      const out = await Promise.race([
        new Response(proc.stdout).text(),
        new Promise((resolve) => setTimeout(() => resolve(""), timeoutMs + 2000)),
      ])
      const code = await proc.exited
      return { code, out }
    } finally {
      clearTimeout(timer)
    }
  } catch (e) {
    await dbg(`run failed: ${script} — ${e}`)
    return { code: -1, out: "" }
  }
}

// Явный opt-out из wake-дельты: строка-маркер в шаблоне команды
// (~/.config/opencode/commands/*.md). Команды с точечным выводом (/glm-usage)
// реестр отложек не озвучивают; сессия при этом не помечается «прокнутой» —
// первый обычный промпт дельту получит.
const NOWAKE = "<!-- derflow:nowake -->"

export default {
  id: "derflow-hooks",
  setup: async (ctx) => {
    const directory = ctx.location?.directory ?? process.cwd()
    await dbg(`setup: dir=${directory}`)
    const woken = new Set()

    const promptReg = await ctx.session.hook("prompt", async (event) => {
      try {
        const sid = event.sessionID ?? "?"
        if ((event.prompt?.text ?? "").includes(NOWAKE)) {
          await dbg("nowake prompt (command), дельта пропущена")
          return
        }
        // Первый промпт сессии ≈ SessionStart: дельта будильника отложки уходит в контекст.
        if (!woken.has(sid)) {
          woken.add(sid)
          const wake = await run(`python3 ${HOME}/.claude/scripts/bl-wake.py`)
          const delta = wake.out.trim()
          if (delta) {
            const text = (event.prompt.text ?? "").concat(`\n\n[derflow wake]\n${delta}`)
            event.prompt.text = text
          }
        }
        // git-статус и канон-дрифт — только в лог, контекст не трогаем.
        const st = await run(
          `b=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) && n=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ') && echo "git: $b · $n uncommitted file(s)" || true`,
        )
        const drift = await run(`python3 ${HOME}/.claude/hooks/canon-drift.py`)
        const line = [st.out.trim(), drift.out.trim()].filter(Boolean).join(" | ")
        if (line) await dbg(`prompt ${sid}: ${line}`)
      } catch (e) {
        await dbg(`prompt hook failed: ${e}`)
      }
    })

    await dbg("setup done")

    return async () => {
      await promptReg?.dispose?.()
    }
  },
}
