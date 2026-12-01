# Changelog

本项目的更改记录在此文件。

All notable changes to this project are documented in this file.

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)；
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-02

### 变更

- 最低支持版本为 AstrBot 4.30.0，`metadata.yaml` 声明 `astrbot_version: ">=4.30.0"`，低于该版本时宿主不加载插件。
- 打回重写取当前会话模型改用异步接口 `get_using_provider_async(umo=...)`。
- README 补一条流式输出开启时 Markdown 清理与分条打回不生效的说明，安装段写明最低版本要求。
- 新增可选的「违规打回重写」：回复被平台判定内容违规拒发时，打回当前模型改写后重发；默认关闭，每次触发多消耗一次模型请求，流式输出下不生效。
- 新增「打回次数」配置项：超长打回与违规打回共用一个次数，拉条 1 到 5，默认 2。

### Changed

- Minimum supported version is AstrBot 4.30.0, declared as `astrbot_version: ">=4.30.0"` in `metadata.yaml`; the host does not load the plugin on lower versions.
- Resolve the current session's model through the asynchronous `get_using_provider_async(umo=...)` when re-writing oversized replies.
- README notes that Markdown cleanup and reply splitting are inactive while streaming output is enabled, and states the minimum version requirement in the installation section.
- Added an optional rewrite on violation: when the platform rejects a reply for content-policy reasons, it is sent back to the current model and resent; off by default, costing one extra model request per trigger and inactive with streaming output.
- Added a bounce-time setting: the length bounce and the violation bounce share one count, a slider from 1 to 5, default 2.

## [1.0.1] - 2026-11-14

### 修复

- 配置备份只保留最近五份，超出部分在备份成功后自动清理，避免长期运行后 `.bak` 文件零散累积。
