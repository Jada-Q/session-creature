# 生物怪 session-creature

> 英文名 Session Creatures。每次 `/end` 收尾时由 Step 5.7 自动生成本场生物怪并打开。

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
