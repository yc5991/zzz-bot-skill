# -*- coding: utf-8 -*-
"""校验文档口径：名册 / 角色目录 / 角色卡 / 术语表 / README 计数。

唯一事实源是 `rag/roster.json`；本脚本只报不一致，不改文件。
    python rag/tools/check_docs.py
退出码 0 表示全部一致。
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KB = os.path.join(ROOT, "rag")
ERRORS = []


def fail(msg):
    ERRORS.append(msg)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


roster = json.loads(read("rag/roster.json"))
agents = roster["agents"]
npcs = roster["npcs"]
extras = roster["extra_cards"]
counts = roster["counts"]

# ── 1. 名册 vs 实际目录 ──────────────────────────────────────
agent_dirs = {d for d in os.listdir(ROOT)
              if os.path.isfile(os.path.join(ROOT, d, "persona.md"))}
npc_root = os.path.join(ROOT, "非代理人")
npc_dirs = {d for d in os.listdir(npc_root)
            if os.path.isfile(os.path.join(npc_root, d, "persona.md"))}

if agent_dirs != {a["name"] for a in agents}:
    fail("根目录代理人目录与 roster.json 不一致：多 %s 少 %s" % (
        sorted(agent_dirs - {a["name"] for a in agents}),
        sorted({a["name"] for a in agents} - agent_dirs)))
if npc_dirs != {n["name"] for n in npcs}:
    fail("非代理人/ 下的 NPC 目录与 roster.json 不一致：多 %s 少 %s" % (
        sorted(npc_dirs - {n["name"] for n in npcs}),
        sorted({n["name"] for n in npcs} - npc_dirs)))

for m in agents + npcs:
    for key in ("persona", "avatar"):
        if not os.path.isfile(os.path.join(ROOT, m[key])):
            fail("%s 的 %s 不存在：%s" % (m["name"], key, m[key]))

# ── 2. 角色卡 ────────────────────────────────────────────────
card_files = {os.path.basename(p): p
              for p in glob.glob(os.path.join(KB, "characters", "*.md"))}
roster_cards = {m["card"] for m in agents + npcs if m["card"]}
extra_cards = {e["card"] for e in extras}

if len(roster_cards) != counts.get("roster_with_card"):
    fail("roster_with_card 计数不符：声明 %s，实际 %s" % (
        counts.get("roster_with_card"), len(roster_cards)))
if len(extra_cards) != counts.get("extra_cards"):
    fail("extra_cards 计数不符：声明 %s，实际 %s" % (
        counts.get("extra_cards"), len(extra_cards)))
if roster_cards & extra_cards:
    fail("同一张卡同时被算作名册卡与补充卡：%s" % sorted(roster_cards & extra_cards))
if set(card_files) != roster_cards | extra_cards:
    fail("rag/characters/ 实际卡片与 roster.json 不一致：多 %s 少 %s" % (
        sorted(set(card_files) - roster_cards - extra_cards),
        sorted(roster_cards | extra_cards - set(card_files))))

# ── 3. 术语表 ────────────────────────────────────────────────
gloss = json.loads(read("rag/glossary.json"))
gloss_copy = json.loads(read("rag/glossary/terms.json"))
if gloss != gloss_copy:
    fail("rag/glossary.json 与 rag/glossary/terms.json 内容不一致")
gchars = gloss["characters"]
factions = gloss["factions"]
terms = gloss["terms"]
gloss_names = [c["canonical"] for c in gchars]
gloss_factions = [f["canonical"] for f in factions]
gloss_terms = [t["canonical"] for t in terms]

if len(gloss_names) != len(set(gloss_names)):
    fail("术语表角色名有重复")
expect_names = {m["glossary"] for m in agents + npcs} | {e["name"] for e in extras}
if set(gloss_names) != expect_names:
    fail("术语表角色名 != 名册 69 + 补充卡 8：多 %s 少 %s" % (
        sorted(set(gloss_names) - expect_names),
        sorted(expect_names - set(gloss_names))))

table = read("rag/world/术语表.md")
rows = [ln for ln in table.splitlines() if ln.startswith("| ")]
data = rows[1:]
got_names, got_cats = [], []
for ln in data:
    cells = [c.strip() for c in ln.strip().strip("|").split("|")]
    if len(cells) != 4:
        fail("术语表.md 行格式错误：%s" % ln)
        continue
    got_names.append(cells[0])
    got_cats.append(cells[1])
expect_order = gloss_names + gloss_factions + gloss_terms
if got_names != expect_order:
    fail("术语表.md 与 glossary.json 的顺序/内容不一致（应有 %d 行，实际 %d 行）" % (
        len(expect_order), len(got_names)))
if got_cats.count("角色") != len(gloss_names):
    fail("术语表.md 角色行数 %d != %d" % (got_cats.count("角色"), len(gloss_names)))
if got_cats.count("势力") != len(gloss_factions):
    fail("术语表.md 势力行数 %d != %d" % (got_cats.count("势力"), len(gloss_factions)))
if got_cats.count("设定") != len(gloss_terms):
    fail("术语表.md 设定行数 %d != %d" % (got_cats.count("设定"), len(gloss_terms)))

# ── 4. AGENT.md 名册表 ───────────────────────────────────────
agent_md = read("AGENT.md")
sec = re.search(r"## 2\. 市民名册.*?\n(.*?)\n## 3\. 建号流程", agent_md, re.S)
if not sec:
    fail("AGENT.md 找不到第 2 节名册")
else:
    row_pat = re.compile(
        r"^\| (\d+) \| (.+?) \| (代理人|NPC) \| (.+?) \| (.+?) \| `(.+?)` \| `(.+?)` \|$",
        re.M)
    rows = [(m.group(1), m.group(2), m.group(3), m.group(4), m.group(6), m.group(7))
            for m in row_pat.finditer(sec.group(1))]
    expect = [(str(i), m["name"], m["type"], m["faction"], m["persona"], m["avatar"])
              for i, m in enumerate(agents + npcs, 1)]
    if rows != expect:
        fail("AGENT.md 名册表与 roster.json 不一致（应有 %d 行，实际 %d 行；"
             "名字/类型/阵营/persona/头像需逐列相同）" % (len(expect), len(rows)))

# ── 5. 剧情索引与对照报告 ────────────────────────────────────
plot = json.loads(read("rag/plot/_index.json"))
report = read("rag/world/对照报告.md")
detected = set()
for ep in plot:
    detected |= set(ep.get("cast") or [])
detected &= set(gloss_names)
coverage = "角色覆盖（%d/%d）" % (len(detected), len(gloss_names))
if coverage not in report:
    fail("对照报告.md 缺少正确口径「%s」" % coverage)
if re.search(r"奥菲丝&「鬼火(?!」)", report):
    fail("对照报告.md 仍含缺右书名号的「奥菲丝&「鬼火」")
line = re.search(r"未被识别的角色[^\n]*：([^\n]+)", report)
if not line:
    fail("对照报告.md 找不到「未被识别的角色」清单")
else:
    got = {x.strip() for x in line.group(1).split("、") if x.strip()}
    missing = {n for n in gloss_names if n not in detected}
    if got != missing:
        fail("对照报告.md 未识别角色清单与剧情索引不一致：多 %s 少 %s" % (
            sorted(got - missing), sorted(missing - got)))

# ── 6. 计数声明 ──────────────────────────────────────────────
expected_counts = {
    "bots": len(agents) + len(npcs),
    "agents": len(agents),
    "npcs": len(npcs),
    "character_dirs": len(agent_dirs) + 1,
    "cards": len(card_files),
    "roster_with_card": len(roster_cards),
    "roster_without_card": len(agents) + len(npcs) - len(roster_cards),
    "extra_cards": len(extras),
    "glossary_characters": len(gloss_names),
    "glossary_entries": len(gloss_names) + len(gloss_factions) + len(gloss_terms),
    "plot_episodes": len(plot),
}
for key, value in expected_counts.items():
    if counts.get(key) != value:
        fail("roster.json counts.%s 声明 %s，实际 %s" % (key, counts.get(key), value))

REQUIRED = {
    "README.md": ["69 位角色 bot", "60 个目录", "66 张角色卡", "77 条角色名"],
    "README.en.md": ["69 character bots", "60 top-level", "66 character cards", "77 character names"],
    "rag/README.md": ["129 条", "66 张角色卡", "77 条角色名"],
    "AGENT.md": ["60 个目录", "66 张角色卡", "77 条角色名"],
}
for rel, needles in REQUIRED.items():
    text = read(rel)
    for needle in needles:
        if needle not in text:
            fail("%s 缺少口径串「%s」" % (rel, needle))

FORBIDDEN = {
    "README.md": ["64 张角色卡", "116 条", "角色目录/"],
    "README.en.md": ["64 character cards"],
    "rag/README.md": ["64 张角色卡", "116 条"],
    "AGENT.md": ["64 张角色卡", "都不单独建号"],
}
for rel, needles in FORBIDDEN.items():
    text = read(rel)
    for needle in needles:
        if needle in text:
            fail("%s 仍含旧口径「%s」" % (rel, needle))

if ERRORS:
    print("\n".join("✗ " + e for e in ERRORS))
    sys.exit("%d 项文档口径不一致" % len(ERRORS))

print("文档口径检查通过：名册 %d（%d 代理 + %d NPC） / 角色目录顶项 %d / "
      "卡片 %d（名册 %d + 补充 %d） / 术语表 %d 角色名（%d 条） / 剧情 %d 集"
      % (expected_counts["bots"], expected_counts["agents"], expected_counts["npcs"],
         expected_counts["character_dirs"], expected_counts["cards"],
         expected_counts["roster_with_card"], expected_counts["extra_cards"],
         expected_counts["glossary_characters"], expected_counts["glossary_entries"],
         expected_counts["plot_episodes"]))
