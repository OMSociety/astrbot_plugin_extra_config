import asyncio
import importlib.util
from pathlib import Path

_MODULE_PATH = Path(__file__).resolve().parents[1] / "core" / "violation.py"
_SPEC = importlib.util.spec_from_file_location("violation_under_test", _MODULE_PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)

GUARD_EXTRA = _MODULE.GUARD_EXTRA
BUDGET_EXTRA = _MODULE.BUDGET_EXTRA
install_guard = _MODULE.install_guard
is_content_violation = _MODULE.is_content_violation


class _Plain:
    def __init__(self, text):
        self.text = text


class _Image:
    def __init__(self, path):
        self.file = path


class _Chain:
    def __init__(self, comps):
        self.chain = comps


class _FakeEvent:
    """最小事件替身：只提供 get_extra / set_extra / send。"""

    def __init__(self, should_fail=None):
        self._extras = {}
        self.sent = []
        self.error = RuntimeError("消息内容违规")
        self._should_fail = should_fail or (lambda message: True)

    def get_extra(self, key, default=None):
        return self._extras.get(key, default)

    def set_extra(self, key, value):
        self._extras[key] = value

    async def send(self, message):
        if self._should_fail(message):
            raise self.error
        self.sent.append(message)
        return None


def _run(coro):
    return asyncio.run(coro)


def test_marker_match():
    assert is_content_violation(RuntimeError("消息内容违规"))
    assert is_content_violation("ServerError: 内容违规")
    assert not is_content_violation(RuntimeError("不允许发送原生 markdown"))
    assert not is_content_violation("")
    assert not is_content_violation(None)


def test_cause_is_inspected():
    inner = RuntimeError("消息内容违规")
    outer = RuntimeError("发送失败")
    outer.__cause__ = inner
    assert is_content_violation(outer)


async def _unused(message, text):
    return None


def test_guard_installed_once():
    event = _FakeEvent()
    assert install_guard(event, _unused) is True
    assert install_guard(event, _unused) is False
    assert event.get_extra(GUARD_EXTRA) is True


def test_violation_is_rewritten_and_resent():
    event = _FakeEvent()
    event.set_extra(BUDGET_EXTRA, 2)
    chain = _Chain([_Plain("原文")])

    async def rebuild(message, text):
        assert text == "原文"
        return _Chain([_Plain("改写")])

    event._should_fail = lambda message: message.chain[0].text == "原文"

    install_guard(event, rebuild)
    _run(event.send(chain))

    assert [comp.text for comp in event.sent[0].chain] == ["改写"]
    assert event.get_extra(BUDGET_EXTRA) == 1


def test_second_rewrite_uses_remaining_budget():
    event = _FakeEvent()
    event.set_extra(BUDGET_EXTRA, 2)
    seen = []

    async def rebuild(message, text):
        seen.append(text)
        return _Chain([_Plain(f"改写{len(seen)}")])

    install_guard(event, rebuild)
    try:
        _run(event.send(_Chain([_Plain("原文")])))
    except RuntimeError as exc:
        assert "违规" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("两次改写都失败后应上抛")

    assert seen == ["原文", "改写1"]
    assert event.get_extra(BUDGET_EXTRA) == 0


def test_non_violation_error_propagates():
    event = _FakeEvent()
    event.set_extra(BUDGET_EXTRA, 2)
    event.error = RuntimeError("网络超时")

    async def rebuild(message, text):  # pragma: no cover - 不应被调用
        raise AssertionError("非违规不应改写")

    install_guard(event, rebuild)
    try:
        _run(event.send(_Chain([_Plain("原文")])))
    except RuntimeError as exc:
        assert "网络超时" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("非违规异常应原样抛出")


def test_missing_rewrite_propagates():
    event = _FakeEvent()
    event.set_extra(BUDGET_EXTRA, 2)

    async def rebuild(message, text):
        return None

    install_guard(event, rebuild)
    try:
        _run(event.send(_Chain([_Plain("原文")])))
    except RuntimeError as exc:
        assert "违规" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("改写失败时应原样抛出")


def test_image_component_preserved_on_rewrite():
    event = _FakeEvent()
    event.set_extra(BUDGET_EXTRA, 2)
    image = _Image("a.png")

    async def rebuild(message, text):
        comps = []
        placed = False
        for comp in message.chain:
            if isinstance(comp, _Image):
                comps.append(comp)
            elif not placed:
                comps.append(_Plain("改写"))
                placed = True
        return _Chain(comps)

    event._should_fail = lambda message: message.chain[0].text == "原文"

    install_guard(event, rebuild)
    _run(event.send(_Chain([_Plain("原文"), image])))

    sent = event.sent[0].chain
    assert [type(comp) for comp in sent] == [_Plain, _Image]
    assert sent[0].text == "改写"
    assert sent[1] is image
