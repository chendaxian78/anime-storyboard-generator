#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_copy_html.py —— 全量稿 → 一键复制页（v1.0.43 审查版）

用法:
    python3 build_copy_html.py <全量稿.md> <输出.html> [页面标题]

原则：块内必须是**可直接粘贴的成品**，不带结构标记、不带指令话术、不带元数据。
- 角色块 = 全片图风 ＋ 人物前缀 ＋ 构图 ＋ 负面（单块即可直接出图）
- 场景块 = 全片图风 ＋ 场景本体 ＋ 负面（跳过"无参考图"的环境块）
- 道具块 = 材质/视角/提示词/负面
- 音色块 = 音色六项＋配音要点＋禁
- 分镜块 = 只取【生成指令】6 段（台账不进复制页）；缺则输出 __MISSING__ 供审查器拦截
"""
import re, sys, json, os

L, R = "\u3010", "\u3011"
LP, RP = "\uff08", "\uff09"


def read(p):
    return open(p, encoding="utf-8").read()


def find_section(txt, num):
    for p in [rf"^#+\s*{L}板块{num}{R}", rf"^{L}板块{num}{R}",
              rf"^#+\s*[一二三四五六七八九十]+、{L}板块{num}{R}", rf"^#+\s*板块{num}"]:
        m = re.search(p, txt, re.M)
        if m:
            nxt = re.search(rf"^(?:#+\s*)?(?:{L}板块|板块)", txt[m.end():], re.M)
            return txt[m.start(): m.end() + nxt.start()] if nxt else txt[m.start():]
    return ""


def strip_md(t):
    """去结构标记与话术，保留正文"""
    lines = []
    for ln in t.split("\n"):
        s = ln.strip()
        if not s:
            lines.append("")
            continue
        if re.fullmatch(L + r"[^" + R + r"]*" + R, s):
            continue
        if s.startswith("###") or s.startswith(">"):
            continue
        if re.search(r"沿用" + L + r"板块[六7]", s):
            continue
        if "以下场景本体" in s or s.startswith("整条＋"):
            continue
        s = re.sub(r"（原样复制[^）]*）", "", s)
        s = re.sub(r"（一字不改[^）]*）", "", s)
        s = re.sub(r"（此处不重复[^）]*）", "", s)
        s = re.sub(r"（v\d[^）]*）", "", s)
        s = s.replace("**", "")
        lines.append(s)
    t = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def subs(blk):
    """按【小标题】切小节 → {标题: 正文}"""
    out = {}
    pos = [(m.start(), m.group(0)) for m in re.finditer(L + r"[^" + R + r"]*" + R, blk)]
    for i, (p, h) in enumerate(pos):
        e = pos[i + 1][0] if i + 1 < len(pos) else len(blk)
        body = strip_md(blk[p + len(h):e])
        if body:
            out.setdefault(h.strip(L + R).replace("**", ""), body)
    return out


def pick(d, keys, excl=()):
    for k in d:
        if any(e in k for e in excl):
            continue
        if any(x in k for x in keys):
            return d[k]
    return ""


def clean_title(t):
    """标题去编号与【】结构标记"""
    t = re.sub(r"^[#\s]*\d+\.\d+\s*", "", t.strip())
    t = t.strip()
    if t.startswith(L) and t.endswith(R):
        t = t[1:-1]
    return t.strip()


def take_after(sec, key):
    i = sec.find(key)
    if i < 0:
        return ""
    body = sec[i + len(key):]
    m = re.search(rf"\n\s*(?:\*\*)?{L}", body)
    if m:
        body = body[:m.start()]
    return strip_md(body)


def blocks(md):
    out = []
    s6, s7, s8 = find_section(md, "六"), find_section(md, "七"), find_section(md, "八")
    s9, s10 = find_section(md, "九"), find_section(md, "十")
    s11 = find_section(md, "十一") or find_section(md, "11")
    s12 = find_section(md, "十二") or find_section(md, "12")

    img = take_after(s6, f"{L}图片提示词{R}")
    vid = take_after(s6, f"{L}视频提示词{R}")
    if not img:
        img = take_after(s6, f"{L}图片风格提示词{R}")
    if not vid:
        vid = take_after(s6, f"{L}视频风格提示词{R}")
    if img:
        out.append(("一", "全局｜图片风格提示词（角色图、场景图共用）", img))

    keep = []
    for m in re.finditer(L + "角色", s7):
        tail = s7[m.end():m.end() + 4]
        if tail.startswith("提示词") or tail.startswith("负面"):
            continue
        keep.append(m.start())
    for i, p in enumerate(keep):
        e = keep[i + 1] if i + 1 < len(keep) else len(s7)
        blk = s7[p:e]
        head = blk[:40]
        nm = re.search(LP + "([^" + RP + "]+)" + RP, head)
        name = nm.group(1) if nm else f"角色{i+1}"
        d = subs(blk)
        pre = pick(d, ("角色提示词", "人物前缀", "外貌", "身份", "人物"),
                   ("图片风格", "构图", "质感", "皮肤", "表情", "负面", "禁止", "参考图"))
        comp = pick(d, ("构图", "版式", "画布", "布局"))
        neg = pick(d, ("负面", "禁止", "避免", "不要"))
        body = "\n\n".join(x for x in [img, pre, comp, neg] if x)
        layout = "六宫格" if ("六宫格" in blk or "2:3" in blk) else ("三视图" if ("16:9" in blk or "四区" in blk) else "")
        out.append(("二", f"角色 {i+1} · {name}" + (f"（{layout}）" if layout else ""), body))

    pos = [m.start() for m in re.finditer(r"^###\s*9\.\d+", s9, re.M)]
    for i, p in enumerate(pos):
        e = pos[i + 1] if i + 1 < len(pos) else len(s9)
        blk = s9[p:e]
        title = clean_title(blk.split("\n", 1)[0])
        if "无参考图" in title:
            continue
        d = subs(blk)
        body = pick(d, ("场景设计", "场景本体"), ("图片风格", "负面", "禁止", "反向视图"))
        if not body:
            body = pick(d, ("场景提示词", "参考图"), ("图片风格", "负面", "禁止"))
        flow = pick(d, ("空间动线", "站位"))
        coord = pick(d, ("坐标", "方位", "鸟瞰"))
        rev = pick(d, ("反向视图",))
        if not body:
            body = strip_md(blk)
        neg = pick(d, ("负面", "禁止", "避免"))
        full = "\n\n".join(x for x in [img, body, flow, coord, rev, neg] if x)
        out.append(("三", f"场景 {i+1} · {title}", full))

    pos = [m.start() for m in re.finditer(r"^###\s*10\.\d+", s10, re.M)]
    for i, p in enumerate(pos):
        e = pos[i + 1] if i + 1 < len(pos) else len(s10)
        blk = strip_md(s10[p:e])
        title = clean_title(s10[p:e].split("\n", 1)[0])
        out.append(("四", f"道具 {i+1} · {title}", blk))

    if vid:
        out.append(("五", "全局｜视频风格提示词（每镜都带）", vid))

    pos = [m.start() for m in re.finditer(L + "@?[^" + R + "]{0,12}角参", s8)]
    for i, p in enumerate(pos):
        e = pos[i + 1] if i + 1 < len(pos) else len(s8)
        blk = s8[p:e]
        head = blk[:40]
        nm = re.search(LP + "([^" + RP + "]+)" + RP, head)
        tag = re.search(r"角参(\d+)", head)
        t = f"音色 · @角参{tag.group(1)}（{nm.group(1)}）" if tag and nm else f"音色 {i+1}"
        if "\uff0f" in head:
            t = "音色 · 预备声线（本段无台词）"
        out.append(("六", t, strip_md(blk)))

    if "全片配音统一约束" in s8:
        i2 = s8.index("全片配音统一约束")
        tail8 = strip_md(s8[i2:])
        if tail8:
            out.append(("六", "全片配音统一约束（配音时同时遵守）", tail8))

    info = take_after(s11, f"{L}脚本基本信息{R}")
    if info:
        out.append(("七", "脚本基本信息（随脚本一起给模型）", info))

    lens = []
    pos = [m.start() for m in re.finditer(L + r"镜头(\d+)", s11)]
    for i, p in enumerate(pos):
        e = pos[i + 1] if i + 1 < len(pos) else len(s11)
        no = re.search(r"镜头(\d+)", s11[p:p + 12]).group(1)
        blk = s11[p:e]
        m6 = re.search(L + "主体" + R + r"[\s\S]*?" + L + "时长" + R + r"[^\n]*", blk)
        body = strip_md(m6.group(0)) if m6 else "__MISSING__"
        out.append(("八", f"镜头 {no}", body.strip()))
        lens.append((no, body.strip()))

    if vid and lens:
        head = re.split(r"\n\s*\n", vid)[0].strip()
        parts = [f"{L}全片风格{R}{head}"]
        for no, body in lens:
            parts.append(f"{L}镜头{no}{R}\n{body}")
        out.append(("九", "整篇自然语言版（可直接喂视频模型）", "\n\n".join(parts)))
    return out


TPL = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITLE__</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f5f7;color:#1a1c1e;font:15px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
header{position:sticky;top:0;z-index:9;background:#fff;border-bottom:1px solid #e6e8eb;padding:14px 16px 10px}
h1{margin:0 0 2px;font-size:17px}.sub{color:#8a9099;font-size:12px;margin-bottom:10px}
nav{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none}nav::-webkit-scrollbar{display:none}
nav a{flex:0 0 auto;text-decoration:none;color:#5a6169;background:#f4f5f7;border:1px solid #e6e8eb;border-radius:14px;padding:5px 11px;font-size:12px}
main{max-width:860px;margin:0 auto;padding:16px}.sec{margin:0 0 18px}
.h{display:flex;align-items:baseline;gap:8px;margin:0 0 6px;padding-left:2px}.h b{font-size:14px}.h span{color:#9aa0a6;font-size:11px}
.card{position:relative;background:#14161a;border-radius:10px;overflow:hidden;border:1px solid #22252b}
pre{margin:0;padding:16px;color:#e8eaed;font:12.5px/1.65 "SF Mono",Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-word}
.btn{position:absolute;top:9px;right:9px;border:0;border-radius:7px;background:#2a2e35;color:#c9ced6;font-size:12px;padding:5px 10px;cursor:pointer}
.btn.ok{background:#1f6f3f;color:#eafff0}
footer{max-width:860px;margin:0 auto 30px;padding:0 16px;color:#9aa0a6;font-size:12px}
</style></head><body>
<header><h1>__TITLE__</h1><div class="sub">共 <b>__N__</b> 块 · 点每块右上角「复制」整段拿走</div><nav id="nav"></nav></header>
<main id="main"></main>
<footer>复制后直接粘贴到出图 / 配音 / 视频工具；块内为完整提示词，无需再改。</footer>
<script>const DATA=__DATA__;const G=__GROUPS__;
document.getElementById('nav').innerHTML=G.map(function(x){return '<a href="#g'+x[0]+'">'+x[1]+'</a>'}).join('');
var main=document.getElementById('main');var cur=null;
DATA.forEach(function(it){if(it.g!==cur){cur=it.g;var d=document.createElement('div');d.id='g'+cur;d.style.height='6px';main.appendChild(d);}
var sec=document.createElement('div');sec.className='sec';
var h=document.createElement('div');h.className='h';var b=document.createElement('b');b.textContent=it.t;
var sp=document.createElement('span');sp.textContent=it.code.length+' 字符';h.appendChild(b);h.appendChild(sp);
var card=document.createElement('div');card.className='card';
var pre=document.createElement('pre');pre.textContent=it.code;
var btn=document.createElement('button');btn.className='btn';btn.textContent='复制';
btn.onclick=function(){copy(it.code,btn)};
card.appendChild(pre);card.appendChild(btn);sec.appendChild(h);sec.appendChild(card);main.appendChild(sec);});
async function copy(t,b){try{await navigator.clipboard.writeText(t);ok(b)}catch(e){
var ta=document.createElement('textarea');ta.value=t;ta.style.position='fixed';ta.style.opacity='0';
document.body.appendChild(ta);ta.focus();ta.select();try{document.execCommand('copy');ok(b)}catch(_){b.textContent='请长按选择'}document.body.removeChild(ta)}}
function ok(b){var o=b.textContent;b.textContent='已复制';b.classList.add('ok');setTimeout(function(){b.textContent=o;b.classList.remove('ok')},1400)}
</script></body></html>"""

NAMES = {"一": "图片风格", "二": "角色图", "三": "场景图", "四": "道具图",
         "五": "视频风格", "六": "音色", "七": "脚本信息", "八": "分镜", "九": "整篇版"}


def build(md_path, out_path, title):
    md = read(md_path)
    bs = blocks(md)
    data = [{"g": g, "t": t, "code": c} for g, t, c in bs]
    groups = []
    for g, t, c in bs:
        if g not in [x[0] for x in groups]:
            cnt = sum(1 for x in bs if x[0] == g)
            groups.append((g, NAMES.get(g, g) if cnt == 1 else NAMES.get(g, g) + " " + str(cnt)))
    html = (TPL.replace("__TITLE__", title).replace("__N__", str(len(data)))
               .replace("__DATA__", json.dumps(data, ensure_ascii=False))
               .replace("__GROUPS__", json.dumps(groups, ensure_ascii=False)))
    open(out_path, "w", encoding="utf-8").write(html)
    return len(data), groups


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    md_p, out_p = sys.argv[1], sys.argv[2]
    title = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(md_p).rsplit(".", 1)[0]
    n, g = build(md_p, out_p, title)
    print(f"块数 {n}｜分组 {g}\n输出 {out_p}")
