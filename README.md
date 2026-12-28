# 中文网文创作 · webnovel-writer-zh

一个可在 Codex 中使用的中文小说写作 Skill。按书建立索引，比较同类场景的文笔，追踪读者期待怎样建立、延迟和兑现。也可以直接带着大纲写下一章。

## 安装

将 [skills/webnovel-writer-zh](skills/webnovel-writer-zh) 整个目录复制到 ~/.codex/skills/ 下，重新打开 Codex 会话。已有同名目录时先核对版本。批量建库需要 Python 3.10+，无额外运行依赖。

## 可以直接这样说

> $webnovel-writer-zh 给我指定的小说目录建库，先核对分章。每本从前中后各选一个连续场景，比较作者怎么写对话、压低期待和兑现爽点，标明抽样范围。

> $webnovel-writer-zh 接着上次进度分析下一批，记录哪些章末问题在次章就有回应，哪些跨了几章才兑现。

> $webnovel-writer-zh 根据大纲续写这一章。叙述保持克制，借鉴 A 对话中的停顿和 B 揭晓信息的顺序，保留主角这次失败。只输出正文。

## 能力与边界

[脚本](skills/webnovel-writer-zh/scripts/library.py) 支持 TXT、Markdown、中文标题识别、SQLite 本地存储、按书去重、长章切片、章末配对和批次进度。每个文件独立计书。标题规则是启发式的，检查分卷、前言、罕见章名和异常长章后再做比较。

[本地操作手册](skills/webnovel-writer-zh/references/library.md) 列出命令、笔记格式和恢复方式。脚本只处理结构和统计；精读、归纳和写作由当前模型分批执行，消耗模型额度。没有常驻后台任务。数据库含全文，请放在仓库外。发送给模型的正文片段遵循所用客户端的数据设置。

[分析方法与原创案例](skills/webnovel-writer-zh/references/craft.md) 覆盖文笔、角色声音、爽点、节奏与钩子。只迁移技法，保留自己故事的人物、世界和情节。

## 测试

在仓库根目录运行 `python -m unittest discover -s tests -v`。测试使用临时目录和自造文本。

## 设计参考

工作流参考 [distill-novels](https://github.com/mol632991-png/distill-novels) 的分书分析思路和 [renwei-style](https://github.com/MAXCUK/renwei/tree/main/skills/renwei-style) 的改稿对比方法。此仓库独立实现，不依赖这两个项目。
