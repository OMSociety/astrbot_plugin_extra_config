# AGENTS.md

AstrBot 插件 `astrbot_plugin_extra_config`（显示名「平台实例附加配置」）。按「机器人」（AstrBot 的 platform 实例）维度提供三项配置：附加提示词、Markdown 格式清理、单轮字数上限（超长回复打回）；另有插件级开关把平台判违规的回复打回改写后重发。

本文件只记录本仓库特有的、工具管不住的事实。

## 命令

```bash
python -m pytest tests -q
```

插件在宿主中以 `data.plugins.<目录名>.<模块>` 的包路径加载。仓库内测试不依赖宿主，纯函数由 `importlib` 按文件路径直接加载。

## 目录职责

| 路径 | 职责 |
| --- | --- |
| `main.py` | 插件类 `ExtraConfigPlugin`；`initialize` 注入字段与补默认值；三个钩子 `on_llm_request`、`on_decorating_result`、`after_message_sent` |
| `core/registry.py` | 机器人页字段注入、机器人条目补默认值、配置备份 |
| `core/hints.py` | 机器人页字段说明文案；包装核心的元数据转换，把文案还原为字面文本 |
| `core/plaintext.py` | Markdown 转纯文本 |
| `core/parts.py` | `[分条]` 标记拆分与单段截断 |
| `core/violation.py` | 违规拒发的判定与发送包装：关键词匹配、幂等包装、改写额度 |
| `tests/` | 纯函数测试，不依赖宿主 |

## 不可违反的约定

1. **中文字段名就是持久化键。** `附加提示词`、`Markdown 格式清理`、`单轮字数上限` 会写进用户配置的 `platform` 条目。改名等于让存量数据失联：必须同步改 `core/registry.py` 的 `FIELD_*`、`FIELD_DEFAULTS`、`FIELD_FEATURES` 与测试，并考虑旧键迁移。
2. **注入的 metadata 只能有 `type`、`default` 与 `invisible`。** 核心会把 `description`/`hint` 改写成 i18n 键，机器人页只认核心自带的翻译表，直接写文案会被显示成裸键。字段说明统一放在 `core/hints.py` 的 `FIELD_TEXT`，由它在核心转换之后还原为字面文本；`FIELD_TEXT` 的键必须与 `core/registry.py` 的字段名一致。
3. **字段可见性每次 `initialize()` 重算。** 插件配置的开关决定把哪些字段标成 `invisible`；保存插件配置会热重载插件，靠这次重跑让开关生效，不要缓存到模块级。
4. **追加到 `req.system_prompt` 的文本必须每个机器人恒定且幂等。** 相同的块不能重复追加；随会话变化的内容不得进系统提示词，会破坏模型侧前缀缓存。
5. **结果修饰顺序固定：先清理，后拆分。** 链中出现非 `Plain` 组件时放弃拆分；清理改动过文本必须调用 `result.use_markdown_(False)`，否则 QQ 官方适配器仍按 markdown 载荷发送。
6. **`[分条]` 是与模型的契约。** 约定写在系统提示词里，发送前按标记拆条。整条回复未超过上限时，必须剥掉模型误写的标记按单条发出，不拆条也不打回。
7. **打回必须走独立调用。** 用 `provider.text_chat(prompt=..., system_prompt=..., contexts=[])`，不经过会话历史；打回产物不得进入下一轮上下文。历史在结果修饰之前落盘，改动钩子时别打乱这个前提。
8. **后续分段在 `after_message_sent` 补发。** 宿主的分段回复开关是全局设置、不能按机器人打开，插件不得去改它；首段留在结果链里走正常发送，其余段落逐条 `event.send()`。
9. **保持包导入。** 插件以包形式加载，模块内用相对导入 `from .core...`；测试不得以顶层 `core` 导入（顶层同名包会遮蔽宿主模块，也容易被当成第三方依赖），一律用 `importlib` 按文件路径加载。
10. **元数据与文档同步。** `metadata.yaml` 是插件识别依据，四个必填字段不能少；插件页展示的行为描述来自钩子 docstring，改行为要改 docstring；改配置项要同步 README 的两张配置表。
11. **发送包装必须幂等，且只包一层。** `core/violation.py` 的 `install_guard` 用 `event.set_extra(GUARD_EXTRA)` 防重复；重复包装会让一次发送变成两次。打回重发必须调包装前的原方法，不能走回包装，否则同一条回复会被连环重发。
12. **打回次数只有一个来源。** 超长打回与违规打回都读 `bounce_times`（默认 2，范围 1-5），不得各写一个常量；违规打回的额度写在 `event` 的 `BUDGET_EXTRA` 上，每次发送失败扣一次，用尽后异常原样上抛，由宿主记日志。改写请求一律 `contexts=[]`，产物不进下一轮上下文。

## 不要做

- 不要为插件引入第三方运行时依赖；确有必要时先建 `requirements.txt` 并说明安装代价。
- 不要手工改生产环境的机器人配置：字段补齐由 `initialize()` 完成，写前有备份。
- 不要直接给插件目录改名。宿主按目录名识别插件，插件配置文件与已加载状态都跟着变；改名要同时处理旧配置文件与安装位置的迁移。
- 不要提交 `__pycache__`、`.pytest_cache` 与 `data/`。

## 验收

一次改动算完成，需同时满足：

1. `python -m pytest tests -q` 全绿。
2. `main.py` 与 `core/` 能以包形式导入，无循环依赖与顶层重名。
3. 行为类改动在宿主重载插件后，机器人页字段与钩子实际输出符合预期。
