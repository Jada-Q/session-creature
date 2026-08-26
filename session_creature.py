#!/usr/bin/env python3
"""会话生物：把 Claude Code 会话 JSONL 变成会呼吸、会看你、会叫、会聊天的生物。

用法:
  python3 session_creature.py              # 最新 6 场会话
  python3 session_creature.py --latest     # 最新 1 场（刚结束的对话）
  python3 session_creature.py --latest 3   # 最新 3 场
  python3 session_creature.py <session-id> [<session-id>...]   # 指定会话

映射: 体型=tokens / 触手=工具(色=种类,长=次数) / 瞳孔=用户轮数 / ×疤=报错
      体色=代码浓度(暖聊天→冷代码) / 呼吸=会话规模 / 叫声=种子声纹 / 台词=数据模板(句句可考)
生成 creatures.html 并自动打开。<10KB 的会话文件视为空会话跳过。
"""
import json, math, hashlib, random, html, sys, webbrowser
from pathlib import Path
from datetime import datetime

PROJECTS = Path.home() / '.claude/projects'

TOOL_COLORS = {
    'Bash': '#e8c547', 'Edit': '#5dd39e', 'Write': '#3fa7d6', 'Read': '#b48ead',
    'Grep': '#c9a0dc', 'Glob': '#9d8df1', 'WebSearch': '#ef6f6c', 'WebFetch': '#f4976c',
    'Task': '#7bdff2', 'Agent': '#7bdff2', 'Skill': '#f2b5d4', 'TodoWrite': '#8e9aaf',
    'exec': '#e8c547', 'patch': '#5dd39e', 'apply_patch': '#5dd39e', 'wait': '#8e9aaf',  # Codex CLI
}
DEFAULT_TOOL_COLOR = '#8e9aaf'
CODE_TOOLS = {'Edit', 'Write', 'Bash', 'NotebookEdit', 'exec', 'patch', 'apply_patch'}

def parse_session(path):
    m = dict(user_turns=0, assistant=0, out_tokens=0, tools={}, errors=0,
             first_ts=None, last_ts=None, title=None)
    with open(path) as f:
        for line in f:
            try:
                o = json.loads(line)
            except Exception:
                continue
            t = o.get('type')
            ts = o.get('timestamp')
            if ts:
                m['first_ts'] = m['first_ts'] or ts
                m['last_ts'] = ts
            if t == 'ai-title':
                m['title'] = o.get('aiTitle') or m['title']
            elif t == 'user':
                c = o.get('message', {}).get('content')
                if isinstance(c, str):
                    m['user_turns'] += 1
                elif isinstance(c, list):
                    has_tr = any(isinstance(x, dict) and x.get('type') == 'tool_result' for x in c)
                    if has_tr:
                        m['errors'] += sum(1 for x in c if isinstance(x, dict)
                                           and x.get('type') == 'tool_result' and x.get('is_error'))
                    elif any(isinstance(x, dict) and x.get('type') == 'text' for x in c):
                        m['user_turns'] += 1
            elif t == 'assistant':
                m['assistant'] += 1
                msg = o.get('message', {})
                u = msg.get('usage') or {}
                m['out_tokens'] += u.get('output_tokens', 0) or 0
                for c in msg.get('content', []) or []:
                    if isinstance(c, dict) and c.get('type') == 'tool_use':
                        n = c.get('name', '?')
                        m['tools'][n] = m['tools'].get(n, 0) + 1
    if m['first_ts'] and m['last_ts']:
        f0 = datetime.fromisoformat(m['first_ts'].replace('Z', '+00:00'))
        f1 = datetime.fromisoformat(m['last_ts'].replace('Z', '+00:00'))
        m['hours'] = max(0.01, (f1 - f0).total_seconds() / 3600)
        m['date'] = f0.strftime('%Y-%m-%d')
    else:
        m['hours'], m['date'] = 0.01, '?'
    return m

def short_tool(n):
    return n.replace('mcp__playwright__browser_', 'PW:').replace('mcp__claude_ai_', '')

def make_lines_en(m, tools_sorted):
    """English line templates — same data slots, every line verifiable"""
    tok = m['out_tokens'] // 1000
    L = []
    e = m['errors']
    if e >= 50:
        L.append(f"Don't ask. I've taken {e} errors.")
        L.append('Every scar has a story.')
    elif e >= 10:
        L.append(f"I've taken {e} errors. All medals.")
    elif e == 0:
        L.append('Zero errors. Squeaky clean.')
    else:
        L.append(f'Only {e} errors. Barely felt it.')
    if tools_sorted:
        n, c = tools_sorted[0]
        L.append(f'My favorite job: {short_tool(n)}, {c} times.')
    if m['hours'] >= 100:
        L.append(f"I'm {m['hours']:.0f} hours old, kid.")
    elif m['hours'] < 1:
        L.append(f"I was born {m['hours']*60:.0f} minutes ago.")
    else:
        L.append(f"I've lived {m['hours']:.1f} hours.")
    L.append(f'My human spoke {m["user_turns"]} times inside me.')
    L.append(f'I hold {tok}k tokens in my belly.')
    L.append(f'{m["date"]}. I remember that day.')
    if m['title']:
        L.append(f'My human calls me "{m["title"][:24]}".')
    return L

def make_lines_ja(m, tools_sorted):
    """日本語セリフ — 同じデータ枠、全部実データ"""
    tok = m['out_tokens'] // 1000
    L = []
    e = m['errors']
    if e >= 50:
        L.append(f'聞かないで。エラー {e} 発も食らったんだ。')
        L.append('傷にはぜんぶ物語がある。')
    elif e >= 10:
        L.append(f'エラー {e} 発、ぜんぶ勲章。')
    elif e == 0:
        L.append('エラーゼロ。ぴっかぴか。')
    else:
        L.append(f'エラーは {e} 回だけ。平気平気。')
    if tools_sorted:
        n, c = tools_sorted[0]
        L.append(f'いちばん好きな仕事は {short_tool(n)}、{c} 回やった。')
    if m['hours'] >= 100:
        L.append(f'{m["hours"]:.0f} 時間も生きてるベテランだぞ。')
    elif m['hours'] < 1:
        L.append(f'生まれて {m["hours"]*60:.0f} 分のひよっこです。')
    else:
        L.append(f'{m["hours"]:.1f} 時間生きてきた。')
    L.append(f'ご主人はぼくの中で {m["user_turns"]} 回しゃべった。')
    L.append(f'おなかに {tok}k トークン入ってる。')
    L.append(f'{m["date"]}、あの日のこと覚えてるよ。')
    if m['title']:
        L.append(f'ご主人はぼくを「{m["title"][:16]}」って呼ぶ。')
    return L

def make_lines(m, tools_sorted):
    """台词全部由真实数据模板生成——每句可考"""
    if LANG == 'en':
        return make_lines_en(m, tools_sorted)
    if LANG == 'ja':
        return make_lines_ja(m, tools_sorted)
    tok = m['out_tokens'] // 1000
    L = []
    e = m['errors']
    if e >= 50:
        L.append(f'别提了，我这辈子挨了 {e} 个报错。')
        L.append('我身上的疤，每道都有故事。')
    elif e >= 10:
        L.append(f'我挨过 {e} 个报错，都是勋章。')
    elif e == 0:
        L.append('我一个报错都没挨过，干干净净。')
    else:
        L.append(f'我就挨过 {e} 次报错，不疼。')
    if tools_sorted:
        n, c = tools_sorted[0]
        L.append(f'我最爱干 {short_tool(n)}，干了 {c} 次。')
    if m['hours'] >= 100:
        L.append(f'我可是活了 {m["hours"]:.0f} 个小时的老家伙。')
    elif m['hours'] < 1:
        L.append(f'我出生才 {m["hours"]*60:.0f} 分钟诶。')
    else:
        L.append(f'我活了 {m["hours"]:.1f} 个小时。')
    L.append(f'主人在我身体里说了 {m["user_turns"]} 句话。')
    L.append(f'我肚子里装着 {tok}k token。')
    L.append(f'{m["date"]}，我记得那天。')
    if m['title']:
        L.append(f'主人叫我「{m["title"][:16]}」。')
    return L

def blob_path(rng, cx, cy, r_base, wobble, spike):
    n = 14
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        r = r_base * (1 + wobble * (rng.random() - 0.5) + spike * (rng.random() ** 3))
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a) * 0.92))
    d = f'M {pts[0][0]:.1f} {pts[0][1]:.1f} '
    for i in range(n):
        p0, p1 = pts[i], pts[(i + 1) % n]
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        d += f'Q {p0[0]:.1f} {p0[1]:.1f} {mx:.1f} {my:.1f} '
    return d + 'Z'

def hsl(h, s, l):
    return f'hsl({h:.0f},{s:.0f}%,{l:.0f}%)'

def creature_svg(sid, m):
    seed = int(hashlib.md5(sid.encode()).hexdigest(), 16)
    rng = random.Random(seed)
    W, H = 560, 500
    cx, cy = W / 2, H / 2 + 10
    tokens = m['out_tokens']
    body_r = 55 + 34 * math.log10(tokens / 1000 + 1.2)
    total_calls = sum(m['tools'].values()) or 1
    code_ratio = sum(v for k, v in m['tools'].items() if k in CODE_TOOLS) / total_calls
    hue = 25 + 230 * code_ratio ** 2.5
    wobble = min(0.16, 0.04 + m['hours'] * 0.02)
    spike = min(0.5, m['errors'] * 0.02)
    body = blob_path(rng, cx, cy, body_r, wobble, spike)

    parts = [f'<rect width="{W}" height="{H}" fill="#101014"/>']
    tools_sorted = sorted(m['tools'].items(), key=lambda kv: -kv[1])[:8]
    n_t = len(tools_sorted)
    for i, (name, cnt) in enumerate(tools_sorted):
        col = TOOL_COLORS.get(name, DEFAULT_TOOL_COLOR)
        a = (-math.pi / 2 + 0.75) + (2 * math.pi - 1.5) * ((i + 0.5) / n_t)
        a += (rng.random() - 0.5) * 0.22
        length = 34 + 30 * math.log2(cnt + 1)
        x0 = cx + (body_r * 0.75) * math.cos(a)
        y0 = cy + (body_r * 0.75) * math.sin(a) * 0.92
        x2 = cx + (body_r * 0.72 + length) * math.cos(a)
        y2 = cy + (body_r * 0.72 + length) * math.sin(a) * 0.92
        px, py = -(y2 - y0), (x2 - x0)
        norm = math.hypot(px, py) or 1
        bend = (rng.random() - 0.5) * length * 0.9
        x1 = (x0 + x2) / 2 + px / norm * bend
        y1 = (y0 + y2) / 2 + py / norm * bend
        w = 6 + 2.2 * math.log2(cnt + 1)
        parts.append(
            f'<g class="tent" style="transform-origin:{x0:.0f}px {y0:.0f}px">'
            f'<path d="M {x0:.1f} {y0:.1f} Q {x1:.1f} {y1:.1f} {x2:.1f} {y2:.1f}" '
            f'stroke="{col}" stroke-width="{w:.1f}" fill="none" stroke-linecap="round"/>'
            f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="{w * 0.85:.1f}" fill="{col}"/></g>')
    bparts = [f'<path d="{body}" fill="{hsl(hue, 62, 58)}" '
              f'stroke="{hsl(hue, 70, 30)}" stroke-width="5"/>']
    for _ in range(min(m['errors'], 10)):
        sa = rng.random() * 2 * math.pi
        sr = body_r * (0.25 + rng.random() * 0.55)
        sx, sy = cx + sr * math.cos(sa), cy + sr * math.sin(sa) * 0.85
        if abs(sy - (cy - body_r * 0.35)) < 30 and abs(sx - cx) < 40:
            continue
        s = 7
        dark = hsl(hue, 70, 24)
        bparts.append(f'<path d="M {sx-s} {sy-s} L {sx+s} {sy+s} M {sx-s} {sy+s} L {sx+s} {sy-s}" '
                      f'stroke="{dark}" stroke-width="3.5" stroke-linecap="round"/>')
    eye_r = 20 + body_r * 0.22
    ex, ey = cx, cy - body_r * 0.32
    pupil = eye_r * (0.35 + 0.5 * min(1, m['user_turns'] / 120))
    bparts.append(
        f'<g class="eyeg" style="transform-origin:{ex:.0f}px {ey:.0f}px">'
        f'<circle class="eyewhite" cx="{ex}" cy="{ey}" r="{eye_r:.1f}" fill="#f5f2ea"/>'
        f'<g class="pupilg">'
        f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{pupil:.1f}" fill="#16161c"/>'
        f'<circle cx="{ex + pupil * 0.35:.1f}" cy="{ey - pupil * 0.35:.1f}" '
        f'r="{max(2.5, pupil * 0.18):.1f}" fill="#f5f2ea"/></g></g>')
    parts.append(f'<g class="bodyg" style="transform-origin:{cx:.0f}px {cy:.0f}px">'
                 + ''.join(bparts) + '</g>')

    cfg = dict(
        seed=seed & 0xffffffff,
        eyeR=round(eye_r, 1), pupilR=round(pupil, 1),
        w=round(0.25 + 0.9 / (1 + tokens / 200000), 3),
        errs=m['errors'],
        f0=round(max(140, 950 - body_r * 4.2)),
        syl=min(6, max(2, len(m['tools']) // 2 + 1)),
        phase=round(rng.random() * 6.28, 2),
        lines=make_lines(m, tools_sorted),
    )
    return ('<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">%s</svg>'
            % (W, H, ''.join(parts))), tools_sorted, code_ratio, cfg

def card(sid, m):
    svg, tools_sorted, code_ratio, cfg = creature_svg(sid, m)
    title = html.escape((m['title'] or sid[:8])[:34])
    legend = ''.join(
        f'<span class="t"><i style="background:{TOOL_COLORS.get(n, DEFAULT_TOOL_COLOR)}"></i>'
        f'{short_tool(n)}×{c}</span>' for n, c in tools_sorted)
    if LANG == 'en':
        stats = (f"{m['date']} · {m['hours']:.1f}h · you: {m['user_turns']} turns · "
                 f"{m['out_tokens'] / 1000:.0f}k tok · {m['errors']} errors · code {code_ratio:.0%}")
    elif LANG == 'ja':
        stats = (f"{m['date']} · {m['hours']:.1f}h · あなた {m['user_turns']} ターン · "
                 f"{m['out_tokens'] / 1000:.0f}k tok · エラー {m['errors']} · コード率 {code_ratio:.0%}")
    else:
        stats = (f"{m['date']} · {m['hours']:.1f}h · 你 {m['user_turns']} 轮 · "
                 f"{m['out_tokens'] / 1000:.0f}k tok · 报错 {m['errors']} · 代码浓度 {code_ratio:.0%}")
    cfg_json = html.escape(json.dumps(cfg, ensure_ascii=False), quote=True)
    return (f'<div class="card" data-c="{cfg_json}">{svg}'
            f'<div class="bubble"></div>'
            f'<div class="meta"><h3>{title}</h3>'
            f'<p>{stats}</p><div class="legend">{legend}</div></div></div>')

RUNTIME = r'''
<script>
const mouse = {x: -9999, y: -9999};
addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);
t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;}}
let actx = null;
addEventListener('pointerdown', () => {   // 首次手势解锁声音
  if(!actx) actx = new (window.AudioContext||window.webkitAudioContext)();
  if(actx.state === 'suspended') actx.resume();
}, {capture: true});
function chirp(c){
  if(!actx || actx.state !== 'running') return;
  const rng = mulberry32(c.seed);
  const t0 = actx.currentTime + 0.01;
  for(let i=0;i<c.syl;i++){
    const o = actx.createOscillator(), g = actx.createGain();
    o.type = 'triangle';
    const f = c.f0 * (0.85 + rng()*0.5);
    const glide = f * (rng()>0.5 ? 1.35 : 0.75);
    const ts = t0 + i*0.115;
    o.frequency.setValueAtTime(f, ts);
    o.frequency.exponentialRampToValueAtTime(glide, ts+0.09);
    g.gain.setValueAtTime(0.0001, ts);
    g.gain.exponentialRampToValueAtTime(0.16, ts+0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, ts+0.13);
    o.connect(g).connect(actx.destination);
    o.start(ts); o.stop(ts+0.15);
  }
}
const C = [];
let speaker = -1;
window.__bubbleLog = [];
const RESPONSES = ['真的假的？','厉害了。','我懂。','啾啾。','就这？','羡慕……','嗯哼。','你们听听——'];

document.querySelectorAll('.card').forEach((cardEl, idx) => {
  const c = JSON.parse(cardEl.dataset.c);
  const svg = cardEl.querySelector('svg');
  const o = {
    idx, c, svg,
    bodyg: svg.querySelector('.bodyg'),
    eyeg: svg.querySelector('.eyeg'),
    eyewhite: svg.querySelector('.eyewhite'),
    pupilg: svg.querySelector('.pupilg'),
    tents: [...svg.querySelectorAll('.tent')],
    bubbleEl: cardEl.querySelector('.bubble'),
    st: {pokeT:-9, blinkT:0, nextBlink:1+Math.random()*4, twitchT:-9,
         nextTwitch:3+Math.random()*5, hoverT:null, squint:1, lineIdx:Math.floor(Math.random()*c.lines.length)}
  };
  C.push(o);
  svg.addEventListener('mouseenter', () => o.st.hoverT = performance.now()/1000);
  svg.addEventListener('mouseleave', () => o.st.hoverT = null);
  svg.addEventListener('pointerdown', () => {
    o.st.pokeT = performance.now()/1000;
    o.st.blinkT = o.st.pokeT;
    speak(idx, nextLine(idx));
  });
});
function nextLine(i){
  const o = C[i];
  o.st.lineIdx = (o.st.lineIdx + 1) % o.c.lines.length;
  return o.c.lines[o.st.lineIdx];
}
function speak(i, text){
  const o = C[i];
  C.forEach(x => { if(x.idx !== i){ x.bubbleEl.classList.remove('on'); clearTimeout(x._bt); } });
  speaker = i;
  chirp(o.c);
  o.bubbleEl.textContent = text;
  o.bubbleEl.classList.add('on');
  window.__bubbleLog.push([i, text]);
  const dur = 1600 + text.length * 65;
  clearTimeout(o._bt);
  o._bt = setTimeout(() => {
    o.bubbleEl.classList.remove('on');
    if(speaker === i) speaker = -1;
  }, dur);
  return dur;
}
// 剧场：随机开腔 + 应答链（单生物时自言自语，无应答链）
async function theater(){
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  await sleep(2500);
  let last = -1;
  while(true){
    await sleep(2800 + Math.random()*4200);
    if(document.hidden || speaker >= 0) continue;
    let a;
    do { a = Math.floor(Math.random()*C.length); } while(C.length > 1 && a === last);
    let dur = speak(a, nextLine(a));
    await sleep(dur + 400);
    last = a;
    if(C.length > 1 && Math.random() < 0.65){
      let b;
      do { b = Math.floor(Math.random()*C.length); } while(b === a);
      const ownStory = Math.random() < 0.45;
      dur = speak(b, ownStory ? nextLine(b) : RESPONSES[Math.floor(Math.random()*RESPONSES.length)]);
      await sleep(dur + 400);
      last = b;
      if(Math.random() < 0.35){
        let d;
        do { d = Math.floor(Math.random()*C.length); } while(d === b);
        dur = speak(d, RESPONSES[Math.floor(Math.random()*RESPONSES.length)]);
        await sleep(dur + 400);
        last = d;
      }
    }
  }
}
theater();
function frame(now){
  const t = now/1000;
  for(const o of C){
    const {c, st} = o;
    const beat = Math.pow(Math.max(0, Math.sin(2*Math.PI*c.w*t + c.phase)), 2.2);
    let s = 1 + 0.035*beat;
    if(o.idx === speaker) s *= 1 + 0.02*Math.sin(t*2*Math.PI*3);
    let sx=1, sy=1;
    const pe = t - st.pokeT;
    if(pe < 1.2){ const k = Math.exp(-5.5*pe)*Math.sin(13*pe)*0.17; sx=1+k; sy=1-k; }
    let rot = 0;
    if(c.errs > 5){
      if(t > st.nextTwitch){ st.twitchT = t; st.nextTwitch = t + 4 + Math.random()*6; }
      const te = t - st.twitchT;
      if(te < 0.12) rot = Math.sin(te*80)*2.2;
    }
    o.bodyg.style.transform = `rotate(${rot}deg) scale(${s*sx},${s*sy})`;
    o.tents.forEach((g,i) => {
      g.style.transform = `rotate(${4.5*Math.sin(2*Math.PI*c.w*0.6*t + i*0.9 + c.phase)}deg)`;
    });
    const r = o.eyewhite.getBoundingClientRect();
    const scale = r.width / (2*c.eyeR);
    let tx = mouse.x, ty = mouse.y;
    if(speaker >= 0 && speaker !== o.idx){
      const sr = C[speaker].eyewhite.getBoundingClientRect();
      tx = sr.left + sr.width/2; ty = sr.top + sr.height/2;
    }
    let dx = (tx - (r.left+r.width/2)) / scale;
    let dy = (ty - (r.top+r.height/2)) / scale;
    const maxOff = (c.eyeR - c.pupilR) * 0.55;
    const len = Math.hypot(dx,dy) || 1;
    const f = Math.min(1, maxOff/len) * Math.min(1, len/220);
    o.pupilg.style.transform = `translate(${dx*f}px, ${dy*f}px)`;
    if(t > st.nextBlink){ st.blinkT = t; st.nextBlink = t + 3 + Math.random()*4.5; }
    const be = t - st.blinkT;
    const blink = (be < 0.14) ? 0.06 : 1;
    const wantSquint = st.hoverT !== null && (t - st.hoverT) > 0.5;
    st.squint += ((wantSquint ? 0.42 : 1) - st.squint) * 0.12;
    o.eyeg.style.transform = `scaleY(${Math.min(blink, st.squint)})`;
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
window.__cc = {speak, C, get speaker(){ return speaker; }};
</script>'''

def latest_sessions(n):
    files = [p for p in PROJECTS.glob('*/*.jsonl') if p.stat().st_size > 10_000]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[:n]

def resolve_id(sid):
    hits = list(PROJECTS.glob(f'*/{sid}.jsonl'))
    if not hits:
        sys.exit(f'找不到会话 {sid}')
    return hits[0]

CODEX_SESSIONS = Path.home() / '.codex/sessions'
ERROR_MARKERS = ('error', 'failed', 'traceback', 'exception', 'denied', 'not found')

def parse_codex_session(path):
    """Codex CLI 适配器：rollout JSONL → 同一套七项指标。
    报错无独立字段，从工具输出文本头部启发式判断（糙但可用）。"""
    m = dict(user_turns=0, assistant=0, out_tokens=0, tools={}, errors=0,
             first_ts=None, last_ts=None, title=None)
    with open(path) as f:
        for line in f:
            try:
                o = json.loads(line)
            except Exception:
                continue
            ts = o.get('timestamp')
            if ts:
                m['first_ts'] = m['first_ts'] or ts
                m['last_ts'] = ts
            p = o.get('payload') or {}
            pt = p.get('type')
            if pt == 'user_message':
                m['user_turns'] += 1
                if not m['title']:
                    txt = p.get('message') or p.get('text') or ''
                    if isinstance(txt, str) and txt.strip():
                        m['title'] = txt.strip().splitlines()[0][:40]
            elif pt == 'agent_message':
                m['assistant'] += 1
            elif pt == 'custom_tool_call':
                n = p.get('name', 'tool')
                m['tools'][n] = m['tools'].get(n, 0) + 1
            elif pt == 'mcp_tool_call_end':
                inv = p.get('invocation') or {}
                n = f"{inv.get('server', 'mcp')}:{inv.get('tool', '?')}"
                m['tools'][n] = m['tools'].get(n, 0) + 1
            elif pt == 'patch_apply_end':
                m['tools']['patch'] = m['tools'].get('patch', 0) + 1
            elif pt == 'custom_tool_call_output':
                out = p.get('output')
                head = ''
                if isinstance(out, list):
                    head = ' '.join(str(x.get('text', '')) for x in out
                                    if isinstance(x, dict))[:200]
                elif isinstance(out, str):
                    head = out[:200]
                if any(k in head.lower() for k in ERROR_MARKERS):
                    m['errors'] += 1
            elif pt == 'token_count':
                info = p.get('info') or {}
                total = info.get('total_token_usage') or {}
                if total.get('output_tokens'):
                    m['out_tokens'] = max(m['out_tokens'], total['output_tokens'])
    if m['first_ts'] and m['last_ts']:
        f0 = datetime.fromisoformat(m['first_ts'].replace('Z', '+00:00'))
        f1 = datetime.fromisoformat(m['last_ts'].replace('Z', '+00:00'))
        m['hours'] = max(0.01, (f1 - f0).total_seconds() / 3600)
        m['date'] = f0.strftime('%Y-%m-%d')
    else:
        m['hours'], m['date'] = 0.01, '?'
    return m

POND_RUNTIME = r'''
<script>
const mouse = {x: -9999, y: -9999};
addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);
t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;}}
let actx = null;
addEventListener('pointerdown', () => {
  if(!actx) actx = new (window.AudioContext||window.webkitAudioContext)();
  if(actx.state === 'suspended') actx.resume();
}, {capture: true});
function chirp(c){
  if(!actx || actx.state !== 'running') return;
  const rng = mulberry32(c.seed);
  const t0 = actx.currentTime + 0.01;
  for(let i=0;i<c.syl;i++){
    const o = actx.createOscillator(), g = actx.createGain();
    o.type = 'triangle';
    const f = c.f0 * (0.85 + rng()*0.5);
    const glide = f * (rng()>0.5 ? 1.35 : 0.75);
    const ts = t0 + i*0.115;
    o.frequency.setValueAtTime(f, ts);
    o.frequency.exponentialRampToValueAtTime(glide, ts+0.09);
    g.gain.setValueAtTime(0.0001, ts);
    g.gain.exponentialRampToValueAtTime(0.14, ts+0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, ts+0.13);
    o.connect(g).connect(actx.destination);
    o.start(ts); o.stop(ts+0.15);
  }
}
const M = [];                       // 全部迷你生物怪
const vis = new Set();              // 视口内的
let speaker = null;
const bubble = document.getElementById('pondbubble');
document.querySelectorAll('.mini').forEach(el => {
  const c = JSON.parse(el.dataset.c);
  const o = {el, c, eyewhite: el.querySelector('.eyewhite'),
             pupilg: el.querySelector('.pupilg'), rect: null,
             lineIdx: Math.floor(Math.random()*c.lines.length)};
  M.push(o);
  el._o = o;
  el.addEventListener('pointerdown', () => speak(o));
});
const io = new IntersectionObserver(es => {
  es.forEach(e => { e.isIntersecting ? vis.add(e.target._o) : vis.delete(e.target._o); });
  recache();
}, {rootMargin: '80px'});
M.forEach(o => io.observe(o.el));
function recache(){
  vis.forEach(o => {
    const r = o.eyewhite.getBoundingClientRect();
    o.rect = {cx: r.left + r.width/2, cy: r.top + r.height/2, scale: r.width/(2*o.c.eyeR)};
  });
}
let scrollT = null;
addEventListener('scroll', () => { clearTimeout(scrollT); scrollT = setTimeout(recache, 150); }, {passive: true});
addEventListener('resize', () => setTimeout(recache, 150));
function nextLine(o){ o.lineIdx = (o.lineIdx+1) % o.c.lines.length; return o.c.lines[o.lineIdx]; }
function speak(o){
  speaker = o; chirp(o.c);
  const r = o.el.getBoundingClientRect();
  bubble.textContent = nextLine(o);
  bubble.style.left = Math.max(8, Math.min(innerWidth-320, r.left + r.width/2 - 150)) + 'px';
  bubble.style.top = Math.max(8, r.top - 64 + scrollY) - scrollY + 'px';
  bubble.classList.add('on');
  clearTimeout(bubble._t);
  bubble._t = setTimeout(() => { bubble.classList.remove('on'); if(speaker===o) speaker=null; }, 2600);
}
setInterval(() => {
  if(document.hidden || speaker || vis.size===0) return;
  if(Math.random() < 0.75){
    const arr = [...vis];
    speak(arr[Math.floor(Math.random()*arr.length)]);
  }
}, 3200);
function frame(){
  let tx = mouse.x, ty = mouse.y;
  if(speaker && speaker.rect){ tx = speaker.rect.cx; ty = speaker.rect.cy; }
  vis.forEach(o => {
    if(!o.rect) return;
    let ex = o.rect.cx, ey = o.rect.cy;
    let ax = (o===speaker) ? mouse.x : tx, ay = (o===speaker) ? mouse.y : ty;
    let dx = (ax - ex) / o.rect.scale, dy = (ay - ey) / o.rect.scale;
    const maxOff = (o.c.eyeR - o.c.pupilR) * 0.55;
    const len = Math.hypot(dx,dy) || 1;
    const f = Math.min(1, maxOff/len);
    o.pupilg.style.transform = `translate(${dx*f}px, ${dy*f}px)`;
  });
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
</script>'''

def build_pond(days):
    """池塘模式：全部会话生物怪按 周x日 日历网格排布"""
    from datetime import date as ddate, timedelta
    cache_path = Path(__file__).parent / '.pond_cache.json'
    try:
        cache = json.loads(cache_path.read_text())
    except Exception:
        cache = {}
    files = [p for p in PROJECTS.glob('*/*.jsonl') if p.stat().st_size > 10_000]
    fresh = {}
    sessions = []
    for p in files:
        st = p.stat()
        key = f'{p}|{st.st_mtime_ns}|{st.st_size}'
        if key in cache:
            m = cache[key]
        else:
            print(f'解析 {p.stem[:8]}...', file=sys.stderr)
            m = parse_session(p)
        fresh[key] = m
        if m['assistant'] == 0 or not m.get('first_ts'):
            continue
        sessions.append((p.stem, m))
    cache_path.write_text(json.dumps(fresh))
    today = ddate.today()
    cutoff = today - timedelta(days=days)
    by_day = {}
    for sid, m in sessions:
        try:
            d = ddate.fromisoformat(m['date'])
        except Exception:
            continue
        if d < cutoff:
            continue
        by_day.setdefault(d, []).append((sid, m))
    if not by_day:
        sys.exit('区间内没有会话')
    start = min(by_day)
    start -= timedelta(days=start.weekday())          # 对齐周一
    total_c = sum(len(v) for v in by_day.values())
    total_tok = sum(m['out_tokens'] for v in by_day.values() for _, m in v)
    max_day_tok = max(sum(m['out_tokens'] for _, m in v) for v in by_day.values())

    rows = []
    d = start
    cur_month = None
    while d <= today:
        if d.month != cur_month:
            cur_month = d.month
            rows.append(f'<div class="month">{d.year}年{d.month}月</div>')
        week_cells = []
        for i in range(7):
            day = d + timedelta(days=i)
            if day > today:
                week_cells.append('<div class="cell future"></div>')
                continue
            items = sorted(by_day.get(day, []), key=lambda x: x[1]['first_ts'])
            day_tok = sum(m['out_tokens'] for _, m in items)
            tint = min(0.30, 0.04 + 0.26 * (day_tok / max_day_tok)) if items else 0
            minis = []
            for sid, m in items:
                svg, _, _, cfg = creature_svg(sid, m)
                svg = svg.replace('<rect width="560" height="500" fill="#101014"/>', '')
                w = int(44 + 30 * math.log10(m['out_tokens'] / 1000 + 1.2))
                breathe = 2.2 + (cfg['seed'] % 17) / 10
                cfg_json = html.escape(json.dumps(cfg, ensure_ascii=False), quote=True)
                minis.append(f'<div class="mini" data-c="{cfg_json}" '
                             f'style="width:{w}px;animation-duration:{breathe:.1f}s" '
                             f'title="{html.escape((m.get("title") or sid[:8])[:40])}">{svg}</div>')
            rows.append(f'<div class="cell" style="background:rgba(93,211,158,{tint:.2f})">'
                        f'<span class="d">{day.month}/{day.day}</span>{"".join(minis)}</div>')
        d += timedelta(days=7)

    out = Path(__file__).parent / 'pond.html'
    out.write_text(f'''<!doctype html><meta charset="utf-8">
<title>生物怪池塘</title>
<style>
 body{{background:#0a0a0e;color:#ddd;font-family:system-ui;margin:0;padding:26px}}
 h1{{font-size:20px;font-weight:600;margin:0 0 4px}}
 .sub{{color:#888;font-size:13px;margin-bottom:18px}}
 .month{{grid-column:1/-1;font-size:15px;color:#e8c547;margin:14px 0 2px;font-weight:600}}
 .grid{{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;max-width:1500px}}
 .wd{{text-align:center;color:#666;font-size:12px;padding:4px 0}}
 .cell{{min-height:120px;border:1px solid #1d1d24;border-radius:10px;position:relative;
   display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:2px;
   padding:18px 4px 6px 4px}}
 .cell.future{{border-style:dashed;opacity:.3}}
 .d{{position:absolute;top:4px;left:8px;font-size:11px;color:#55555f}}
 .mini{{cursor:pointer;animation:breathe 3s ease-in-out infinite}}
 .mini svg{{width:100%;display:block}}
 @keyframes breathe{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.045)}}}}
 #pondbubble{{position:fixed;width:300px;background:#f5f2ea;color:#16161c;font-size:15px;
   line-height:1.45;padding:9px 14px;border-radius:14px;border-bottom-left-radius:4px;
   opacity:0;transition:opacity .15s;pointer-events:none;z-index:9;
   box-shadow:0 6px 24px rgba(0,0,0,.6)}}
 #pondbubble.on{{opacity:1}}
</style>
<h1>生物怪池塘</h1>
<div class="sub">近 {days} 天 · {total_c} 只生物怪 · {total_tok/1e6:.1f}M tokens ——
一格一天，哪天生物多、格子绿，哪天你干得多 · <b>它们会自己聊天，戳谁谁说话</b></div>
<div class="grid">
<div class="wd">一</div><div class="wd">二</div><div class="wd">三</div><div class="wd">四</div>
<div class="wd">五</div><div class="wd">六</div><div class="wd">日</div>
{''.join(rows)}</div>
<div id="pondbubble"></div>
{POND_RUNTIME}''')
    print(out)
    webbrowser.open(out.as_uri())

LANG = 'zh'

def main():
    global LANG
    args = sys.argv[1:]
    langs = [lg for f, lg in (('--en', 'en'), ('--ja', 'ja')) if f in args] or ['zh']
    args = [a for a in args if a not in ('--en', '--ja')]

    def render(pairs, base):
        global LANG
        for lg in langs:
            LANG = lg
            suffix = '' if lg == 'zh' else f'-{lg}'
            write_gallery([card(sid, m) for sid, m in pairs], f'{base}{suffix}.html')

    if '--codex' in args:
        i = args.index('--codex')
        n = int(args[i + 1]) if len(args) > i + 1 and args[i + 1].isdigit() else 6
        files = sorted(CODEX_SESSIONS.glob('**/*.jsonl'),
                       key=lambda p: p.stat().st_mtime, reverse=True)[:n]
        if not files:
            sys.exit('没有找到 Codex 会话（~/.codex/sessions）')
        pairs = []
        for p in files:
            m = parse_codex_session(p)
            if m['user_turns'] == 0 and m['out_tokens'] == 0:
                continue
            print(f"{p.stem[-12:]}  {m['date']}  tok={m['out_tokens']//1000}k "
                  f"err={m['errors']} tools={len(m['tools'])}", file=sys.stderr)
            pairs.append((p.stem, m))
        render(pairs, 'creatures-codex')
        return
    if '--pond' in args:
        i = args.index('--pond')
        days = int(args[i + 1]) if len(args) > i + 1 and args[i + 1].isdigit() else 90
        build_pond(days)
        return
    if not args:
        paths = latest_sessions(6)
    elif args[0] == '--latest':
        n = int(args[1]) if len(args) > 1 else 1
        paths = latest_sessions(n)
    else:
        paths = [resolve_id(a) for a in args]
    if not paths:
        sys.exit('没有找到会话文件')

    pairs = []
    for p in paths:
        m = parse_session(p)
        if m['assistant'] == 0:
            print(f'跳过空会话 {p.stem[:8]}', file=sys.stderr)
            continue
        print(f"{p.stem[:8]}  {m['date']}  tok={m['out_tokens']//1000}k "
              f"err={m['errors']} tools={len(m['tools'])}", file=sys.stderr)
        pairs.append((p.stem, m))
    render(pairs, 'creatures')

HEADERS = {
    'zh': '''<h1>生物怪</h1>
<div class="sub">体型=token量 · 触手=工具 · 瞳孔=你的发言轮数 · ×疤=报错 · 体色=代码浓度 ·
台词全部来自真实数据 · <b>戳谁谁说话 · 第一次点击后才有声音（浏览器规矩）</b></div>''',
    'en': '<h1>Session Creatures</h1><div class="sub">size=tokens · tentacles=tools · '
          'pupil=your turns · scars=errors · hue=code ratio · every line comes from real data · '
          '<b>poke to make it talk · sound unlocks after first click</b></div>',
    'ja': '<h1>Session Creatures</h1><div class="sub">体の大きさ=トークン量 · 触手=使ったツール · '
          '瞳=あなたの発言ターン · ×傷=エラー · 色=コード率 · セリフは全部本物のデータ · '
          '<b>つつくと喋る · 音は最初のクリックで解禁（ブラウザの決まり）</b></div>',
}

def write_gallery(cards, filename='creatures.html'):
    if not cards:
        sys.exit('全部是空会话，没有生物可生成')

    cols = min(len(cards), 3)
    runtime = RUNTIME
    RESP_ZH = "const RESPONSES = ['真的假的？','厉害了。','我懂。','啾啾。','就这？','羡慕……','嗯哼。','你们听听——'];"
    if LANG == 'en':
        runtime = runtime.replace(RESP_ZH,
            "const RESPONSES = ['No way.','Impressive.','I feel you.','Chirp chirp.','That all?','Jealous...','Mmhm.','Listen to this—'];")
    elif LANG == 'ja':
        runtime = runtime.replace(RESP_ZH,
            "const RESPONSES = ['マジで？','すごいじゃん。','わかる〜。','ピヨピヨ。','それだけ？','うらやましい……','ふーん。','聞いてよ——'];")
    out = Path(__file__).parent / filename
    out.write_text(f'''<!doctype html><meta charset="utf-8">
<title>生物怪</title>
<style>
 body{{background:#0a0a0e;color:#ddd;font-family:system-ui;margin:0;padding:28px}}
 h1{{font-size:20px;font-weight:600;margin:0 0 6px}}
 .sub{{color:#888;font-size:13px;margin-bottom:22px}}
 .grid{{display:grid;grid-template-columns:repeat({cols},1fr);gap:20px;max-width:{cols*470}px}}
 .card{{background:#101014;border:1px solid #26262e;border-radius:14px;overflow:hidden;position:relative}}
 .card svg{{width:100%;display:block;cursor:pointer}}
 .bubble{{position:absolute;top:12px;left:50%;transform:translate(-50%,6px) scale(.85);
   background:#f5f2ea;color:#16161c;font-size:28px;font-weight:500;line-height:1.45;
   padding:14px 24px;border-radius:22px;border-bottom-left-radius:6px;max-width:88%;opacity:0;
   transition:all .18s ease-out;pointer-events:none;z-index:5;
   box-shadow:0 6px 24px rgba(0,0,0,.6)}}
 .bubble.on{{opacity:1;transform:translate(-50%,0) scale(1)}}
 .meta{{padding:12px 16px 14px}}
 .meta h3{{margin:0 0 4px;font-size:14px;color:#eee;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
 .meta p{{margin:0 0 8px;font-size:11.5px;color:#8a8a95}}
 .legend{{display:flex;flex-wrap:wrap;gap:6px}}
 .t{{font-size:10.5px;color:#aaa;display:flex;align-items:center;gap:4px}}
 .t i{{width:9px;height:9px;border-radius:50%;display:inline-block}}
 .tent,.bodyg,.eyeg,.pupilg{{transform-box:view-box}}
</style>
{HEADERS.get(LANG, HEADERS['zh'])}
<div class="grid">{''.join(cards)}</div>
{runtime}''')
    print(out)
    webbrowser.open(out.as_uri())

if __name__ == '__main__':
    main()
