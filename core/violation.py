"""把平台「内容违规」拒发转成一次打回重发。

平台适配器抛出的异常会一路冒到 respond 阶段被记日志，宿主没有失败回调，
因此这里包装事件对象上的 `send`，在捕获到违规类异常时换成改写后的消息链重发。
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

GUARD_EXTRA = "extra_config:send_guard"
BUDGET_EXTRA = "extra_config:violation_budget"

# 平台侧文案会变，命中不到时行为回退到「异常照常上抛」，不产生副作用
VIOLATION_MARKERS = (
    "消息内容违规",
    "内容违规",
    "含有违规内容",
    "内容不合规",
    "违规内容",
)


def is_content_violation(error: BaseException | str | None) -> bool:
    """判断异常是否由平台内容审核拒绝发送引起。"""
    text = _error_text(error)
    return bool(text) and any(marker in text for marker in VIOLATION_MARKERS)


def _error_text(error: BaseException | str | None) -> str:
    if error is None:
        return ""
    if isinstance(error, str):
        return error
    if not isinstance(error, BaseException):
        return str(error)

    parts = []
    current: Any = error
    for _ in range(2):
        parts.append(str(current))
        nxt = current.__cause__ or current.__context__
        if not isinstance(nxt, BaseException):
            break
        current = nxt
    return "\n".join(parts)


def _chain_text(message: Any) -> str:
    chain = getattr(message, "chain", None) or []
    texts = [str(getattr(comp, "text", "") or "") for comp in chain]
    return "\n".join(t for t in texts if t).strip()


def install_guard(
    event: Any,
    rebuild: Callable[[Any, str], Awaitable[Any]],
) -> bool:
    """给事件的 `send` 包一层违规打回；已包过返回 False。

    `rebuild` 收到原消息链与原文，返回可直接重发的消息链，失败返回 None。
    """
    if event.get_extra(GUARD_EXTRA):
        return False

    original = event.send

    async def guarded(message: Any) -> Any:
        try:
            return await original(message)
        except Exception as exc:
            if not is_content_violation(exc):
                raise

            current = message
            while True:
                remaining = event.get_extra(BUDGET_EXTRA, 0) or 0
                text = _chain_text(current)
                if remaining <= 0 or not text:
                    raise
                event.set_extra(BUDGET_EXTRA, remaining - 1)
                try:
                    replacement = await rebuild(current, text)
                except Exception:
                    raise exc from None
                if replacement is None:
                    raise
                try:
                    await original(replacement)
                    return None
                except Exception as inner:
                    if not is_content_violation(inner):
                        raise
                    current = replacement

    event.set_extra(GUARD_EXTRA, True)
    event.send = guarded
    return True

    event.set_extra(GUARD_EXTRA, True)
    event.send = guarded
    return True
