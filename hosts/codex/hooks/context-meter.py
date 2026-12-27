#!/usr/bin/env python3
"""Codex: размер контекста сессии на каждый промпт — порт `core/hooks/context-meter.py`.

Ядро опознаёт среду по `ZCODE_SESSION_ID` и `transcript_path` из stdin, и у
Codex нет ни того, ни другого: показание, правило и рычаг расщепления — три
части, которых в Codex не было ни одной. Замер 26–27.12.2026 (сессия
`01a2a474`, gpt-6.2-astra, 273 запроса, DF-86): без показания контекст дорос
до 244 тыс. и сжёг три окна квоты по 5 часов; 97,9% входа — токены из кэша, но
платится и за них: 1 млн стоит 7–9% окна.

Источник — rollout сессии, последняя запись `event_msg/token_count`: она несёт
обе величины сразу — вход последнего запроса (`info.last_token_usage.
input_tokens`) и окно модели (`info.model_context_window`). Сверка по 25
rollout 27.12.2026: 1333 записи из 1333 совпали с `token_usage_record`;
записи до 923 Б и идут после каждого ответа модели — хватает хвоста файла.

Пороги ниже, чем у Claude и ZCode: окно 258 400 большое, платится не выходом
за него, а квота за кэш, поэтому расщепление нужно задолго до края. Расчёт на том же
логе (та же работа; в начале хода сверх порога контекст стартует заново с
30–45 тыс.): без расщепления — 100% потерь и 3,0 окна; порог 80 тыс. — 48% и
1,3; 100 тыс. — 61% и 1,8; 60 тыс. — 45% и 1,3.

Вход — хук `UserPromptSubmit`: stdin JSON, `session_id` — id сессии, он же хвост
имени rollout; вывод — plain stdout, он уходит в контекст модели; код всегда 0,
без показания метр молчит. Контракт — документация Codex и исходники тега
`rust-v0.180.0`: живого сэмпла stdin на 27.12.2026 не было.

shortcut: метр меряет на промпте — длинный автономный ход без промпта он не
видит (для события после инструмента нужен JSON-вывод); дополнить, когда хвосты
ходов снова сожгут окно.
"""
import glob, json, os, sys

WARN, LOUD = 80_000, 100_000
TAIL_BYTES = 1_000_000


def codex_home():
    return os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")


def rollout_path(thread):
    """Rollout сессии по id или "". По имени файла, а не по `state_5.sqlite`:
    имя базы зависит от версии схемы, раскладка `sessions/GGGG/MM/DD/` — нет.
    Сжатые старые rollout (`.jsonl.zst`) здесь не нужны."""
    if not thread:
        return ""
    hit = glob.glob(os.path.join(codex_home(), "sessions", "*", "*", "*",
                                 f"rollout-*-{thread}.jsonl"))
    return hit[0] if hit else ""


def measure(path):
    """(вход последнего запроса, окно модели) из хвоста rollout; нет — (None, None)."""
    try:
        with open(path, "rb") as f:
            size = os.fstat(f.fileno()).st_size
            if size > TAIL_BYTES:
                f.seek(size - TAIL_BYTES)
                f.readline()          # выбросить обрезанную строку
            lines = f.read().decode("utf-8", "replace").split("\n")
    except OSError:
        return None, None
    for line in reversed(lines):
        if '"token_count"' not in line:
            continue
        try:
            info = (json.loads(line).get("payload") or {}).get("info") or {}
            ctx = (info.get("last_token_usage") or {}).get("input_tokens")
        except (ValueError, AttributeError):
            continue                  # rollout пишут прямо сейчас — строка не целиком
        if ctx:
            return ctx, info.get("model_context_window")
    return None, None


def line(n, window):
    """Строка метра: показание и текст порога. Оба порога и их тексты — только здесь."""
    msg = f"ctx: {n / 1000:.0f}k"
    if window:
        msg += f"/{window / 1000:.0f}k ({100 * n / window:.0f}%)"
    if n >= LOUD:
        msg += (" ‼ расщепи сессию САМ: доведи хендофф до «здесь и сейчас», позови "
                "HAND_CLIENT=codex ~/.zcode/scripts/hand.sh <каталог> [файл] "
                "и продолжай в новой сессии")
    elif n >= WARN:
        msg += " ⚠ дальше каждый ход платит за этот контекст — предложи расщепление"
    return msg


def main():
    """Вход хука `UserPromptSubmit`: stdin JSON → показание последнего запроса."""
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    thread = payload.get("session_id") if isinstance(payload, dict) else None
    n, window = measure(rollout_path(thread))
    if n:
        print(line(n, window))
    return 0


def self_test():
    """Синтетический rollout во временном доме Codex: источник, хвост, отсутствие, вход."""
    import io, tempfile
    home = tempfile.mkdtemp(prefix="ctxmeter-codex.")
    os.environ["CODEX_HOME"] = home  # хук дома читает дом отсюда же
    thread = "01234567-89ab-cdef-0123-456789abcdef"
    d = os.path.join(home, "sessions", "2026", "12", "27")
    os.makedirs(d)
    path = os.path.join(d, f"rollout-2026-12-27T00-00-00-{thread}.jsonl")
    usage = {"input_tokens": 123456, "total_tokens": 123999}
    recs = [
        {"type": "session_meta", "payload": {"id": thread}},
        {"type": "response_item", "payload": {"text": "x" * (TAIL_BYTES + 500)}},
        {"type": "event_msg", "payload": {"type": "token_count",
                                          "info": {"last_token_usage": usage,
                                                   "model_context_window": 258400}}},
        {"type": "event_msg", "payload": {"type": "token_count", "info": None}},
        {"type": "event_msg", "payload": {"type": "task_complete"}},
    ]
    with open(path, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    assert rollout_path(thread) == path, rollout_path(thread)
    assert rollout_path("") == "" and not rollout_path("ffffffff-0000-0000-0000-000000000000")
    assert measure(path) == (123456, 258400), measure(path)
    assert measure(os.path.join(home, "nope.jsonl")) == (None, None)

    out = sys.stdout

    def run(stdin):                # вход хука → stdout main()
        sys.stdin, sys.stdout = io.StringIO(stdin), io.StringIO()
        assert main() == 0
        return sys.stdout.getvalue()

    assert run(json.dumps({"session_id": thread})) == line(123456, 258400) + "\n"
    assert run('{"session_id": "ffffffff-0000-0000-0000-000000000000"}') == ""
    assert run("not json") == "" and run("{}") == "" and run("[]") == ""
    sys.stdout = out
    assert line(50_000, 258400) == "ctx: 50k/258k (19%)"
    assert line(90_000, 258400) == ("ctx: 90k/258k (35%) ⚠ дальше каждый ход платит "
                                    "за этот контекст — предложи расщепление")
    assert line(123456, 258400) == ("ctx: 123k/258k (48%) ‼ расщепи сессию САМ: доведи "
                                    "хендофф до «здесь и сейчас», позови HAND_CLIENT=codex "
                                    "~/.zcode/scripts/hand.sh <каталог> [файл] "
                                    "и продолжай в новой сессии")
    print(f"ok: {path}")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        sys.exit(main())
