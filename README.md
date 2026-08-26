# 生物怪 Session Creatures

Grow a living creature from every AI conversation. 把每一场 Claude Code 会话变成一只会呼吸、会看你、会叫、会互相聊天的生物怪。

![pond — a living calendar of your coding life](docs/pond.png)

*The pond: a living calendar. Busier days grow more (and bigger) creatures — a GitHub contribution graph, but alive.*

## Quickstart (English)

Requires **Python 3.8+** and [Claude Code](https://claude.com/claude-code) (creatures grow from your local Claude Code session logs — nothing is uploaded, everything runs on your machine).

```bash
git clone https://github.com/Jada-Q/session-creature.git
cd session-creature
python3 session_creature.py --latest --en   # the conversation you just finished
python3 session_creature.py --en            # your latest 6 sessions, one creature each
python3 session_creature.py --pond          # the pond: last 90 days as a living calendar
python3 session_creature.py --codex         # Codex CLI sessions (~/.codex/sessions) instead
python3 session_creature.py --en --ja       # generate English + Japanese galleries in one run
```

Languages: Chinese (default), English (`--en`), Japanese (`--ja`) — flags combine, one file per
language (`creatures.html` / `creatures-en.html` / `creatures-ja.html`).

**Supported sources**: Claude Code (full fidelity) and OpenAI Codex CLI (`--codex`; error scars
are heuristic — Codex logs have no explicit error field). Using another tool? Open an issue and
tell me which one — an adapter is a ~50-line parser that fills seven numbers.

How a creature grows — every trait comes from real session data:

| trait | data |
|-------|------|
| body size | output tokens |
| tentacles | tools used (one color per tool, length = call count) |
| pupil | how many turns you spoke |
| × scars | errors taken |
| hue | code ratio (warm = chat, cool = code) |
| voice | seeded triangle-wave chirp — unique per session, same forever |
| speech | template lines filled with its own real numbers |

Poke a creature and it talks. Hover half a second to pet it. Leave them alone and they chat with each other. Sound unlocks after your first click (browser autoplay rules). `md5(session id)` seeds the RNG, so the same conversation always grows the same creature — your own little rose.

把 Claude Code 会话 JSONL 变成会呼吸、会看你、会叫、会互相聊天的生物。
每场对话（包括看不到成果的）都留下一只可看、可戳、可听的具象生命。

## 用法

```bash
python3 ~/Desktop/Projects/session-creature/session_creature.py            # 最新 6 场会话
python3 ~/Desktop/Projects/session-creature/session_creature.py --latest   # 刚结束的那场
python3 ~/Desktop/Projects/session-creature/session_creature.py --latest 3 # 最新 3 场
python3 ~/Desktop/Projects/session-creature/session_creature.py <session-id>
python3 ~/Desktop/Projects/session-creature/session_creature.py --pond      # 池塘：近90天全部生物怪日历
python3 ~/Desktop/Projects/session-creature/session_creature.py --pond 30   # 池塘：近30天
```

池塘模式（pond.html）：周×日日历网格，一格一天；哪天生物怪多、格子越绿，哪天你干得越多
（比 GitHub 贡献图生动版）。全部活体：呼吸、瞳孔跟随、自发聊天、戳谁谁说话。
解析结果缓存在 `.pond_cache.json`，首跑慢、之后秒开。

生成 `creatures.html` 并自动打开。<10KB 的会话文件视为空会话跳过。

## 映射规则（全部来自真实数据，零编造）

| 特征 | 数据 |
|------|------|
| 体型 | 输出 token 量 |
| 触手 | 用过的工具（每种一色，长度=次数） |
| 瞳孔 | 你的发言轮数 |
| ×疤 | 报错次数 |
| 体色 | 代码浓度（暖=聊天，冷=代码） |
| 呼吸节奏 | 会话规模（越大越沉） |
| 叫声 | 会话种子合成声纹（体型→音高，工具种类→音节） |
| 台词 | 数据模板生成，句句可考 |

交互：眼神跟随鼠标 / 有生物说话时全场转头看它 / 戳谁谁说话 / 悬停半秒=抚摸眯眼 /
声音需首次点击解锁（浏览器 autoplay 规矩）。

## 技术

纯 Python 标准库生成单文件 HTML（SVG + 原生 JS + Web Audio），零依赖、零联网、
对话内容一个字不出机器（页面只含统计数字和衍生图形）。

诞生于 2026-08-25 会话，dogfood 观察期至 09-01：一周后还在跑 → 考虑并入 /end；
没在跑 → 它安静做个玩具。
