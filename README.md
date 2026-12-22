<div align="center">

<h1><img src="https://raw.githubusercontent.com/OMSociety/astrbot_plugin_extra_config/main/logo.png" width="192" alt="平台实例附加配置图标" /><br />平台实例附加配置</h1>
<p><strong>给每个机器人各配一份表达规范</strong> —— 附加提示词 · Markdown 兜底清理 · 超长回复打回分条</p>

[![Version](https://img.shields.io/github/v/tag/OMSociety/astrbot_plugin_extra_config?label=version)](CHANGELOG.md)
[![AstrBot](https://img.shields.io/badge/AstrBot-%E2%89%A54.30.0-6f42c1.svg)](https://github.com/AstrBotDevs/AstrBot)
[![License](https://img.shields.io/badge/license-MIT--NA-green.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/OMSociety/astrbot_plugin_extra_config)](https://github.com/OMSociety/astrbot_plugin_extra_config/stargazers)
[![Issues](https://img.shields.io/github/issues/OMSociety/astrbot_plugin_extra_config)](https://github.com/OMSociety/astrbot_plugin_extra_config/issues)

[功能概览](#功能概览) • [用法示例](#用法示例) • [快速开始](#快速开始) • [配置项说明](#配置项说明) • [更新日志](CHANGELOG.md)

</div>

## 功能概览

### 附加提示词

「附加提示词」在该机器人每次请求模型前，追加到系统提示词的末尾；同一机器人的这段文本恒定，不影响上游前缀缓存。字段默认空，表示不追加任何内容。

它适合写平台特有的表达规范：QQ 官方机器人可以使用标题、粗体、列表与代码块，微信侧则要求不使用任何 Markdown 语法、用短句与文字序号分点。

### Markdown 格式清理

打开「Markdown 格式清理」后，该机器人的回复在发送前会把文本组件中的 Markdown 语法清理成纯文本：去掉标题井号、粗体与斜体标记、行内代码反引号、图片与链接语法、引用符号与分隔线，表格改为按行排列的文本，无序列表改为「·」。围栏代码块保留代码原文、只去掉围栏，链接改写为「文字 地址」。

该开关只处理纯文本回复，图片、语音等非文本消息不受影响；同时会把该条结果标记为纯文本，避免支持 Markdown 的适配器再按 Markdown 发送。

### 超长回复打回

开启后，该机器人的系统提示词末尾会多一条约定：回复较长时用 `[分条]` 把内容分成多条消息，每条不超过「单轮字数上限」。

发送前按以下顺序处理：

1. 回复里已有 `[分条]`，按标记切成多条，首条正常发送，其余依次补发，间隔 0.8 秒。
2. 没有标记且整条超过上限，打回当前模型，要求按同样约定重写，次数取「打回次数」（默认 2）。
3. 每条仍然超过上限时，按句末截断并补省略号。

打回只改写排版与长度，不新增事实、不改变结论。整条回复只包含文本组件时才处理；含图片、语音等组件时保持原样发送。

分条约定每轮随系统提示词下发，打回本身是一次独立请求，不写入会话历史；模型在短回复里仍可能写出 `[分条]`，此时标记会被剥掉、按单条发送。

### 违规打回重写

平台以自己的内容审核为由拒发时，回复通常只会出现在日志里，用户端看不到任何回应。打开「违规打回重写」后，插件会捕获这次发送失败，把原文打回当前模型改写一次再重发。

改写要求：知道这次被拒即可，避开可能导致违规的表述，只输出正文，不解释改了什么。改写同样是一次独立请求，不写入会话历史。

- 打回次数与超长回复共用同一个配置项，每次发送失败消耗一次，用尽后错误照常记入日志，用户端收不到这条回复。
- 只处理文本；图片、文件等非文本组件被拒时不触发改写，按原样报错。
- 流式输出开启时回复不经过本插件，该能力不生效。
- 每次触发会多消耗一次模型请求，因此默认关闭。

## 用法示例

两个平台各填一份「附加提示词」，内容不同，互不干扰：

```text
# QQ 官方机器人（支持 Markdown）
可以使用标题、粗体、列表与代码块；需要分点时优先用 Markdown 列表，
表格用于对比多项内容。

# 微信（不支持 Markdown）
不要使用任何 Markdown 语法；小标题用【】包裹，分点用「1. 2. 3.」，
每段控制在两三行以内，链接直接贴出完整地址。
```

微信侧同时打开「Markdown 格式清理」作为兜底：即使模型偶尔写出 `**粗体**`、`# 标题`，发送前也会被清理为纯文本。

## 快速开始

### 第一步：安装

AstrBot WebUI → 插件市场 → 搜索「平台实例附加配置」。

插件要求 AstrBot 4.30.0 或更高版本。`metadata.yaml` 声明了 `astrbot_version: ">=4.30.0"`，宿主在加载、重载与安装时都会校验；低于该版本时插件不会被加载。

### 第二步：在机器人页配置

打开「机器人」页，编辑要配置的机器人，在「接入设置」中填写「附加提示词」，按需打开「Markdown 格式清理」、填写「单轮字数上限」，保存。

> **提示**：这三个字段是机器人级配置，出现在「机器人」页的「接入设置」里，不在插件页。首次加载插件时，配置里缺少这些字段的机器人会自动补上默认值，写入前在 `cmd_config.json` 同目录留一份带时间戳的备份，旧备份只保留最近五份。字段值保存后即时生效；字段行与说明文案由插件在加载时注入，插件未启用或加载失败时不会出现，重载插件后刷新机器人页即可更新。「单轮字数上限」填 0 表示不限制，不打回；插件页里关掉某个功能的启用开关后，机器人页对应的字段会隐藏。

> **注意**：在「服务提供商」页打开「流式输出」（`provider_settings.streaming_response`）后，回复由流式片段直接交给平台适配器，不经过发送前的 `on_decorating_result` 钩子，Markdown 清理与超长回复打回都不执行，宿主也会为此打印一条警告日志；需要这两项功能时先关闭流式输出。

## 配置项说明

三项机器人级配置按机器人（平台实例）分别保存在 `cmd_config.json` 的 `platform` 条目里，多个机器人各自生效、互不影响；插件的启用开关只决定对应功能是否可用。

插件自身配置（「插件」页内该插件的设置）：

| 配置项 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `enable_prompt` | bool | `true` | 启用附加提示词；关闭后机器人页隐藏该字段，也不注入 |
| `enable_clean` | bool | `true` | 启用 Markdown 清理；关闭后机器人页隐藏该开关 |
| `enable_bounce` | bool | `false` | 启用超长回复打回；关闭后机器人页隐藏字数上限字段 |
| `enable_violation_bounce` | bool | `false` | 启用违规打回重写；回复被平台判违规时改写后重发 |
| `bounce_times` | int | `2` | 回复超长或判违规时最多改写几次，拉条 1 到 5 |
| `debug` | bool | `false` | 在日志中输出注入、清理与打回的明细，便于排查 |

机器人级配置（由插件自动补入，无需手工创建）：

| 配置项 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `附加提示词` | text | 空 | 追加到该机器人系统提示词末尾的文本 |
| `Markdown 格式清理` | bool | `false` | 是否把该机器人的回复清理为纯文本 |
| `单轮字数上限` | int | `0` | 单条消息的字数上限，0 表示不限制，不打回 |

插件配置落在 `data/config/astrbot_plugin_extra_config_config.json`，结构如下：

```json
{
  "enable_prompt": true,
  "enable_clean": true,
  "enable_bounce": false,
  "debug": false
}
```

## 更新日志

> **[查看更新日志 →](CHANGELOG.md)**

## 支持与致谢

如果这个插件对你有帮助，欢迎点亮 Star，有问题和建议请提交 [Issue](https://github.com/OMSociety/astrbot_plugin_extra_config/issues) 或 [Pull Request](https://github.com/OMSociety/astrbot_plugin_extra_config/pulls)。

- [AstrBot](https://github.com/AstrBotDevs/AstrBot) 开源聊天机器人框架

## 许可证与作者

本项目采用 [MIT-NA（MIT No Anthropic）许可证](LICENSE)。

[@OMSociety](https://github.com/OMSociety)
