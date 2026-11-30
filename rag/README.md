# 绝区零 · 世界观 × 剧情 RAG 知识库

把「BWiki 角色/世界观资料」和「77 集主线剧情转写（已做术语校正）」合并成一个可检索的目录。
生成日期：2026-10-30。

## 目录

| 路径 | 内容 |
|---|---|
| `roster.json` | 名册唯一事实源：69 位角色（59 代理人 + 10 NPC）+ 8 张名册外补充卡 + 各计数 |
| `world/世界观.md` | 空洞、以太、绳匠、邦布、势力等设定（按小节切分） |
| `world/术语表.md` | 129 条规范名：角色 77 / 势力 20 / 设定 32，带别名与拼音（77 条角色名 = 名册 69 + 补充卡 8） |
| `world/考据/*.md` | 米游社「世界观考据」16 篇（仅摘要+原文链接） |
| `world/势力.md` | 按阵营归类的角色名单（带链接） |
| `world/时间线.md` | **游戏内时间线**：纪元、旧都陷落、三季主线章节与开放问题 |
| `characters/*.md` | 66 张角色卡：58 张名册成员卡 + 8 张补充卡（不建号；菲欧妮与 10 位 NPC 暂无卡），含官方档案、详细情报、天赋背景台词、剧情相关 |
| `plot/<季>/Pxx.md` | 77 集校正后正文，顶部带「角色 / 设定 / 章节」对照卡 |
| `plot/索引.md` | 全剧目录 |
| `index/kb.sqlite` | 检索库（SQLite FTS5 + BM25），4.6 MB |
| `glossary/terms.json` | 术语表数据 |
| `glossary/corrections.jsonl` | 已应用的 3473 处替换（237 种变体） |
| `glossary/review.md` | 保留未替换的歧义项清单 |
| `tools/query.py` | 查询脚本（jieba + FTS5） |
| `tools/build_kb.py` | 重建脚本 |

> 计数口径以 `roster.json` 为唯一事实源；改完名册/卡片后跑 `python rag/tools/check_docs.py` 校验。

## 检索

```bash
python tools/query.py "妮可和法厄同是什么关系" -k 5
python tools/query.py "零号空洞是什么" --kind world -k 5
python tools/query.py "以骸" --kind character -k 3
python tools/query.py "第三季结局" --season 第三季 -k 3
python tools/query.py "邦布" --json
```

- `--kind`：`plot` 剧情 / `character` 角色卡 / `world` 世界观，默认全部
- `--season`：`第一季` / `第二季` / `第二季尾音` / `第三季`（句中提到季名会自动带上）
- 剧情结果带 `集号 + 时间戳`，可直接回原片定位

## 规模

| 项 | 数值 |
|---|---|
| 剧情 | 77 集 / 61 小时 28 分 / 624,339 字 |
| 角色卡 | 66 张（58 张名册卡 + 8 张补充卡） |
| 检索块 | 2,686（剧情 1,795 / 角色 790 / 世界观 101） |
| 体积 | 6.95 MB（含索引） |

## 术语校正

自动替换 3,473 处、237 种同音变体，主要几类：

| 正确 | 转写里 | 次数 |
|---|---|---|
| 绳匠 | 神将 / 圣将 / 省将 | 399 |
| 邦布 | 帮部 / 帮布 | 329 |
| 法厄同 | 法恶童 / 法额童 / 法恶同… | 170 |
| 爱芮 | 艾瑞 | 215 |
| 云岿山 | 云奎山 / 云窥山… | 232 |
| 以骸 | 乙孩 / 蚁孩 / 乙骸… | 215 |
| 妮可 | 尼克（+ 部分「你可」） | 60+ |

**故意没替换的**（都是普通词，盲替会误伤）：`你可`（77 处里多数是“你可以/你可要”）、
`轻易`（青衣）、`签下`（千夏）、`帮不`（帮不上忙）、`遗骸`、`隐骸`、`席德`系列（东西的/关系的/学习的）、
`丽娜`（店里那台）、`音擎`（隐情/引擎）。完整清单见 `glossary/review.md`。

## 重建

需要项目里的 `参考wiki/`、`_work/bili-transcribe/raw_fixed/`、`_work/rag/glossary.json`：

```bash
python tools/build_kb.py
```

> ⚠️ 本仓库**不含** `参考wiki/` 与 `_work/`，纯 clone 上 `build_kb.py` 跑不通（会在读 `参考wiki/世界观.md` 时报 FileNotFoundError）。
> `index/kb.sqlite`、`characters/`、`plot/` 都是随仓库提交的构建产物，只查询不需要重建。

## 部署到云电脑

只查不改的话，把整个 `rag/` 拷过去即可：

```bash
pip install jieba
python tools/query.py "零号空洞"
```

不需要 GPU、不需要模型、不需要联网；`query.py` 只依赖 Python 3.10+ 和 jieba。

## 限制

- 检索是 **BM25 关键词**，不是语义向量：问“谁背叛了谁”这类纯语义问题召回一般；
  问人名/地名/术语/剧情关键词很准。要语义检索可以再加 bge-small-zh（约 95 MB）做混合召回。
- 剧情正文来自本地 ASR，专有名词仍可能有残余同音误差；引用原台词前建议对时间戳看画面。
- 角色卡是 wiki 清洗稿，技能数值已剔除；需要技能细节回 `参考wiki/角色/`。

## 许可

- wiki 内容来自 [BWiki 绝区零](https://wiki.biligame.com/zzz/首页)，CC BY-NC-SA 4.0。
- 剧情转写为本机 faster-whisper 生成，仅供个人学习/创作参考。
