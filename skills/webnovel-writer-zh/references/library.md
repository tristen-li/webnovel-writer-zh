# 本地操作

使用 Python 3.10+ 标准库。脚本路径相对 SKILL.md。以下用 library.py 代指实际绝对路径。把数据库和笔记放在用户项目的私有资料目录，和原文目录、Skill 安装目录分开。数据库包含正文，勿提交或上传。脚本本身离线运行，模型分析时选中的文本会进入当前会话。

```sh
python library.py --db shelf.sqlite3 index "原文目录"
python library.py --db shelf.sqlite3 status
python library.py --db shelf.sqlite3 read BOOK --start 10 --limit 1
python library.py --db shelf.sqlite3 edges BOOK --start 1 --limit 8
python library.py --db shelf.sqlite3 next BOOK --limit 2
python library.py --db shelf.sqlite3 save batch.json
python library.py --db shelf.sqlite3 notes BOOK --start 1 --limit 10
```

用 status 的 id 替换 BOOK。递归扫描 .txt 和 .md，每个文件视作一部作品，支持 UTF-8、带 BOM 的 UTF-16 和 GB18030。相同字节跳过，改过的文件另存为新版本，综合时只选目标版本。检查首、中、尾标题、序章、目录和异常章长。标题未识别时在副本上把章节行规范为“第1章 标题”，重新索引。卷首有正文时也占一个 chapter。无标题的长文可切片阅读，不能据此分析断章。

stats 中 chars 为含标点的非空白字符数，paragraphs 为非空行，sentences 按句末标点粗分，short 为不超过 12 字符的句段，quoted 为常见引号内字符数，另有标点计数。引语比例只作对话密度的近似值。

## 抽样和续跑

- n 是书内连续片号，从 1 开始。chapter 是索引章序，part/total 指章内分片，每片最多 6000 个字符。分页用上一批末尾 n 加一。read 按片取正文，edges 只返回章末和次章开头各至多 350 字；后者适合筛选，不能证明已兑现。
- 快速比较时按 parts 的前、中、后段各取连续片，再按对话、行动、揭示、过渡等场景补样。抽样报告写清片号。全量任务逐书循环 next → 读正文 → save，直到 next 返回空数组。每次只取上下文能承载的批次。重启使用同一数据库和 next，默认从首个未完成片接续。
- 每片精读后写 UTF-8 JSON 数组，再 save。用真实 book、n。字段都要有内容。暂时没有证据写“未见”或“待下片核实”。只看过章尾或统计数据不能标记精读。重复或未知片号会回滚本批。notes 读已保存记录。纠错另写带片号的更正记录，汇总时优先读取。
- 每个剧情单元结束后汇总一次。用“承诺编号、建立片、升级片、兑现片、代价、未决问题”追踪跨章关系。续跑前读取上一单元摘要和最近笔记。未兑现时保留未决，避免在切片处虚构结局。报告每书 reviewed/parts、抽样范围和未覆盖部分。

```json
[{"book":"替换为书号","n":1,"event":"修钟人发现钟慢了七分钟","style":"先报数字，再用短问句追查","pace":"从街景缩到表盘，放慢一刻","hook":"谁调过钟？待核实","payoff":"建立时间差，尚未兑现"}]
```
