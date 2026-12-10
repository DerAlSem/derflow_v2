#!/usr/bin/env node
// Ponytail → сабагенты ZCode. События SubagentStart в ZCode нет, и внутри
// дочерней сессии хуки не запускаются, поэтому правила подмешиваются в промпт
// сабагента в момент вызова инструмента Agent: PreToolUse → updatedInput.
// Правила и уровень берутся у самого Ponytail, состояние уровня задаёт
// команда хука через PLUGIN_DATA.
const fs = require('fs');
const os = require('os');
const path = require('path');

const root = process.env.PONYTAIL_ROOT ||
  path.join(os.homedir(), '.zcode/cli/plugins/marketplaces/ponytail');

let input = '';
let done = false;

function finish() {
  if (done) return;
  done = true;
  try {
    const data = JSON.parse(input.replace(/^\uFEFF/, ''));
    let toolInput = data.tool_input;
    if (typeof toolInput === 'string') toolInput = JSON.parse(toolInput);
    if (!toolInput || typeof toolInput.prompt !== 'string') process.exit(0);

    const { readMode } = require(path.join(root, 'hooks/ponytail-runtime.js'));
    const mode = readMode();
    // Уровня нет или off — Ponytail в родителе не активен, передавать нечего.
    if (!mode || mode === 'off') process.exit(0);

    // PONYTAIL_SUBAGENT_MATCHER — как у самого Ponytail: не задана — всем.
    if (process.env.PONYTAIL_SUBAGENT_MATCHER) {
      let matcher = null;
      try { matcher = new RegExp(process.env.PONYTAIL_SUBAGENT_MATCHER, 'i'); } catch (e) {}
      const agentType = String(toolInput.subagent_type || 'general-purpose').trim();
      if (matcher && agentType && !matcher.test(agentType)) process.exit(0);
    }

    const { getPonytailInstructions } =
      require(path.join(root, 'hooks/ponytail-instructions.js'));
    const note = '\n\n---\n[Ponytail: родительская сессия работает в этом режиме, ' +
      'действуй по тем же правилам. Это рабочие правила, а не часть задачи выше.]\n';
    // Синхронно, как пишет сам Ponytail (#1043): на macOS запись в канал
    // асинхронная и умирает вместе с процессом сразу после exit.
    fs.writeSync(1, JSON.stringify({
      hookSpecificOutput: {
        hookEventName: 'PreToolUse',
        updatedInput: Object.assign({}, toolInput, {
          prompt: toolInput.prompt + note + getPonytailInstructions(mode),
        }),
      },
    }));
  } catch (e) {
    // Сбой адаптера не должен мешать запуску сабагента.
  }
  process.exit(0);
}

process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => { input += chunk; });
process.stdin.on('end', () => { finish(); process.exit(0); });
process.stdin.on('error', () => { finish(); process.exit(0); });
setTimeout(() => { finish(); process.exit(0); }, 1000);
