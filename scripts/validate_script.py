# -*- coding: utf-8 -*-
"""anime-storyboard-generator 分镜文档机械校验器 v1.0（v1.0.37 起随技能交付）
用法: python3 validate_script.py <分镜md文件>
      python3 validate_script.py --list   # 列出全部检查项（项数以本命令为准）
只做可机械判定的项；语义项（因果/钩子/表演/美感）不在此列，仍归审片。
退出码: 0=无 FAIL；1=有 FAIL
"""
import re, sys

SHOT_RE = re.compile(r'【镜头(\d+)[：:]\s*([\d.]+)\s*[-–]\s*([\d.]+)\s*秒】')
FIELD_RE = re.compile(r'^[├└]─\s*\*{0,2}([^：*]+?)\*{0,2}(?:（[^）]*）)?\*{0,2}：(.+)$', re.M)
BASE = {'中近景': 28, '特写': 16, '近景': 24, '中景': 34, '全景': 0, '远景': 0}

S1 = ['景别','拍摄角度','机位高度','构图','角色位置','场景空间方位','承接状态','场景环境','群演在场声明','谁面对谁','轴线','机位','光影色彩','画面内容','运镜','声音','节奏','目的','台词/内心独白','转场']
S2 = ['人物一致性','在场角色声明','入场/离场','群演在场声明','场景环境','景别','拍摄角度','机位高度','构图','机位','光影色彩','画面内容','运镜','声音','节奏','目的','台词/内心独白','转场']


def grade_key(js):
    for k in ('中近景', '特写', '近景', '中景', '全景', '远景'):
        if k in js:
            return k
    return '中景'


def is_closeup(js):
    k = grade_key(js)
    return k in ('特写', '近景')
NEG_RE = re.compile(r'(没有|没|未|不曾|并未)[^，。；！？]{0,6}(接|伸手|动|说|抬|追|看|回|笑|出声|落|应)')
TIME_RE = re.compile(r'(刚(?!才)|正在|瞬间|之时|忽然|突然|立刻|马上|一边)')
HAND_RE = re.compile(r'(手|握|递|翻|捻|摸|指|腕|捧|掐)')
AZI_RE = re.compile(r'主光[^｜|]*?[（(]([^）)]+)[）)]')
AZI_WORDS = ('右前上方', '左前上方', '右后上方', '左后上方', '上方偏左', '上方偏右',
             '正上方', '上方', '下方偏左', '下方偏右', '下方',
             '右上方', '左上方', '右下方', '左下方', '右后', '左后', '右前', '左前',
             '正前', '正后', '画左', '画右', '画面左', '画面右', '画面左后', '画面右后',
             '下往上', '自下往上', '上往下', '顶光', '底光')
MOVE_WORDS = ('随持机人', '随人移动', '随人物', '随光柱', '随镜头')


def light_segments(f):
    out = []
    for seg in re.split(r'[｜|]', f.get('光影色彩', '')):
        m = re.search(r'[（(]([^）)]+)[）)]', seg)
        if not m:
            continue
        name = seg[:m.start()]
        name = re.sub(r'(主光|辅光|环境光|环境|光源|＋|\+)', '', name)
        name = re.sub(r'\d+K', '', name)
        name = re.split(r'[，,]', name)[0].strip(' 　')
        out.append((name or '未名', m.group(1)))
    return out


CN_ORDER = ['一','二','三','四','五','六','七','八','九','十','十一','十二','十三']
BLOCK_KEY = {'一':'原文诊断','二':'剧情分析','三':'角色识别','四':'画面调度','五':'剧本时长',
             '六':'美术风格','七':'角色参考图','八':'角色音色','九':'场景参考图','十':'道具参考图',
             '十一':'脚本','十二':'自然语言编译','十三':'画面崩坏'}
HEAD_RE = re.compile(r'^【板块([一二三四五六七八九十]+)】([^\n（(]*)', re.M)
NAMES = ['板块序', '板块齐全（13）', '时长闭合', '字段数', '字段名与顺序', '镜头编号连续',
         '单脚本≤30秒', '台词负载（按落点）', '画面内容≤120', '末帧锚', '末镜结尾状态',
         '否定动作', '时间态词', '光位可解析', '光位方位（按光源分组）', '手部特写配额',
         '暗光镜占比（≤1:6）', '前因提示（物件来源）', '在场角色提示', '目的+转场']


def block_checks(txt):
    hs = HEAD_RE.findall(txt)
    if len(hs) < 2:
        return [('板块序', '单板块稿，不适用', 'PASS'), ('板块齐全（13）', '单板块稿，不适用', 'PASS')]
    seq = [h[0] for h in hs]
    bad_name = [f'板块{n}应为{BLOCK_KEY[n]}，实为{nm.strip()[:10]}'
                for n, nm in hs if n in BLOCK_KEY and BLOCK_KEY[n][:2] not in nm]
    order = '顺序正确' if seq == CN_ORDER[:len(seq)] else '实际 ' + '/'.join(seq)
    return [('板块序', order, 'PASS' if seq == CN_ORDER[:len(seq)] else 'FAIL'),
            ('板块齐全（13）',
             '齐全' if len(hs) == 13 and not bad_name else f'{len(hs)} 个' + ('；' + '；'.join(bad_name) if bad_name else ''),
             'PASS' if len(hs) == 13 and not bad_name else 'FAIL')]


SPK_RE = re.compile(r'([\d.]+)[–\-]([\d.]+)s[^；;。]*?(说话|说|问|答|念|道|喊|报|应|低语|耳语|台词)')


def speak_seconds(s):
    segs = SPK_RE.findall(s['f'].get('节奏', ''))
    tot = sum(float(b) - float(a) for a, b, _ in segs)
    return tot if tot > 0 else (s['t1'] - s['t0']) * 0.8


def azi_norm(s):
    if any(w in s for w in MOVE_WORDS):
        return 'MOVE'
    for w in AZI_WORDS:
        if w in s:
            return w
    return None
PUNCT = '，。？！、；：·（）()　 \n\t“”‘’'


def parse(path):
    txt = open(path, encoding='utf-8').read()
    a = re.search(r'#+\s*【板块十一】', txt)
    b = re.search(r'#+\s*【板块十二】', txt)
    if a and b and b.start() > a.start():
        txt = txt[a.start():b.start()]
    total = re.search(r'时长：\s*(\d+(?:\.\d+)?)\s*秒', txt)
    shots, m = [], list(SHOT_RE.finditer(txt))
    for i, s in enumerate(m):
        body = txt[s.end(): m[i + 1].start() if i + 1 < len(m) else len(txt)]
        pairs = [(m.group(1).strip(), m.group(2).strip()) for m in FIELD_RE.finditer(body)]
        f = dict(pairs)
        shots.append(dict(no=int(s.group(1)), t0=float(s.group(2)), t1=float(s.group(3)), f=f,
                          order=[k for k, _ in pairs]))
    return shots, (float(total.group(1)) if total else None), txt


def chars(s):
    return len(re.sub('[' + PUNCT + ']', '', s))


def scene_key(s):
    env = s['f'].get('场景环境', '')
    m = re.search(r'S-([A-Z])', env)
    if m: return m.group(1)
    for k, v in (('正厅','A'), ('库房','B'), ('后门','C')):
        if k in env: return v
    return '?'


def run(path):
    txt = open(path, encoding='utf-8').read()
    shots, decl, body_txt = parse(path)
    res = block_checks(txt)
    sig = round(sum(x['t1'] - x['t0'] for x in shots), 2)
    res.append(('时长闭合', f'Σ={sig}s / 标注{decl}s', 'PASS' if decl and abs(sig - decl) < 0.05 else 'FAIL'))
    bad = [s['no'] for s in shots if len(s['f']) != (20 if s['no'] == 1 else 18)]
    res.append(('字段数', '异常镜 ' + str(bad) if bad else '全齐', 'FAIL' if bad else 'PASS'))
    bad_names = []
    for s in shots:
        exp = S1 if s['no'] == 1 else S2
        got = s['order']
        if got != exp:
            i = 0
            while i < min(len(got), len(exp)) and got[i] == exp[i]:
                i += 1
            g = got[i] if i < len(got) else '（缺）'
            e = exp[i] if i < len(exp) else '（多出）'
            bad_names.append(f"镜{s['no']} 第{i + 1}位 期望「{e}」实为「{g}」")
    res.append(('字段名与顺序', '；'.join(bad_names[:4]) + ('…' if len(bad_names) > 4 else '') if bad_names else '20/18 全对',
                'FAIL' if bad_names else 'PASS'))
    nums = [s['no'] for s in shots]
    res.append(('镜头编号连续', '/'.join(map(str, nums)) if nums != list(range(1, len(nums) + 1)) else '1..N',
                'PASS' if nums == list(range(1, len(nums) + 1)) else 'FAIL'))
    n_decl = len(re.findall(r'时长：\s*[\d.]+\s*秒', body_txt))
    over = decl is not None and decl > 30.0 + 1e-6
    over_sig = sig > 30.0 + 1e-6
    if n_decl > 1:
        res.append(('单脚本≤30秒', f'多脚本稿（{n_decl} 处时长声明），逐块人工核', 'WARN'))
    elif over or over_sig:
        res.append(('单脚本≤30秒', f'声明{decl}s／Σ{sig}s（上限30s）', 'FAIL'))
    else:
        res.append(('单脚本≤30秒', f'声明{decl}s／Σ{sig}s', 'PASS'))
    fail = []
    for s in shots:
        n = sum(chars(x) for x in re.findall(r'「(.+?)」', s['f'].get('台词/内心独白', '')))
        lim = BASE[grade_key(s['f'].get('景别', ''))]
        dur = s['t1'] - s['t0']
        spk = speak_seconds(s)
        if n and (n > lim or (spk and n / spk > 6.0)):
            fail.append(f"镜{s['no']}({n}字/落点{spk:.1f}s={n / spk:.1f}字秒,上限{lim})")
    res.append(('台词负载（按落点）', '；'.join(fail) if fail else '全部达标', 'FAIL' if fail else 'PASS'))
    over = [f"镜{s['no']}({chars(s['f'].get('画面内容', ''))}字)" for s in shots
            if chars(s['f'].get('画面内容', '')) > 120]
    res.append(('画面内容≤120', '；'.join(over) if over else '全部达标', 'FAIL' if over else 'PASS'))
    miss = [s['no'] for s in shots if '末帧' not in s['f'].get('节奏', '')]
    res.append(('末帧锚', '缺:' + str(miss) if miss else '全有', 'FAIL' if miss else 'PASS'))
    _ms = list(SHOT_RE.finditer(body_txt))
    tail = body_txt[_ms[-1].start():] if _ms else body_txt
    has_end = '结尾状态' in tail
    res.append(('末镜结尾状态', '已写' if has_end else '末镜块内未找到「结尾状态」', 'PASS' if has_end else 'FAIL'))
    hits = [f"镜{s['no']}「{mt.group(0)}」" for s in shots for mt in NEG_RE.finditer(s['f'].get('画面内容', ''))]
    res.append(('否定动作', (f'{len(hits)}处 ' + '；'.join(hits[:6]) + ('…' if len(hits) > 6 else '')) if hits else '0处',
                'FAIL' if hits else 'PASS'))
    hits = [f"镜{s['no']}「{mt.group(0)}」" for s in shots for mt in TIME_RE.finditer(s['f'].get('画面内容', ''))]
    res.append(('时间态词', (f'{len(hits)}处 ' + '；'.join(hits)) if hits else '0处', 'FAIL' if hits else 'PASS'))
    grp = {}
    for s in shots:
        for name, azi in light_segments(s['f']):
            a = azi_norm(azi)
            if a is None or a == 'MOVE':
                continue
            grp.setdefault(name, {}).setdefault(a, []).append(s['no'])
    no_light = []
    for s in shots:
        raw = s['f'].get('光影色彩', '')
        if not raw:
            continue
        segs = light_segments(s['f'])
        if any(azi_norm(a) for _, a in segs):
            continue
        if any(w in raw for w in AZI_WORDS):
            continue
        no_light.append(s['no'])
    res.append(('光位可解析', '镜' + str(no_light) + ' 光影色彩无带方位光源' if no_light else '逐镜可解析',
                'FAIL' if no_light else 'PASS'))
    multi = {k: v for k, v in grp.items() if len(v) > 1}
    desc = '；'.join(f"{k}:{len(v)}种方位{ {a: ns for a, ns in v.items()} }" for k, v in grp.items())
    detail = '；'.join(f"{k} 出现{len(v)}种方位{list(v)}（镜{sum(v.values(), [])}）" for k, v in multi.items())
    res.append(('光位方位（按光源分组）', detail if multi else (desc or '无可解析光位'), 'WARN' if multi else 'PASS'))
    hand = [s['no'] for s in shots
            if is_closeup(s['f'].get('景别', ''))
            and HAND_RE.search(s['f'].get('画面内容', ''))]
    res.append(('手部特写配额', f'{len(hand)}镜 {hand}（上限2/30秒）', 'WARN' if len(hand) > 2 else 'PASS'))
    dark, tot = [], len(shots)
    for s in shots:
        m = re.search(r'1[:：](\d+)', s['f'].get('光影色彩', ''))
        if m and int(m.group(1)) >= 6:
            dark.append(s['no'])
    ratio = len(dark) / tot if tot else 0
    res.append(('暗光镜占比（≤1:6）', f'{len(dark)}/{tot}={ratio:.0%}（上限70%）' + (f' 暗光镜{dark}' if dark else ''),
                'WARN' if ratio > 0.7 else 'PASS'))
    SRC_RE = re.compile(r'(从[^，。；]{0,6}(落下|滚出|掉下|滑出|滑开)|脱手|滑落|跌落)')
    SRC_OK = re.compile(r'(掏出|掌心|握着|端|持|捏|攥|摊着|袋里|手里|口袋|腰后|背上|刀鞘)')
    src = []
    for i, s in enumerate(shots):
        c = s['f'].get('画面内容', '')
        prev = shots[i - 1]['f'].get('画面内容', '') if i else ''
        if SRC_RE.search(c) and not SRC_OK.search(c) and not SRC_OK.search(prev):
            src.append(s['no'])
    res.append(('前因提示（物件来源）', f'镜{src} 出现落/脱/滑，同镜未交代来源，走片三问之一' if src else '无提示',
                'WARN' if src else 'PASS'))
    weak = []
    for s in shots:
        roster = re.findall(r'@角参(\d+)', s['f'].get('角色位置', '') + s['f'].get('在场角色声明', ''))
        pic = s['f'].get('画面内容', '')
        miss_p = [n for n in sorted(set(roster), key=int) if f'@角参{n}' not in pic]
        if miss_p:
            weak.append(f"镜{s['no']}缺@角参{'/'.join(miss_p)}")
    res.append(('在场角色提示', '；'.join(weak) if weak else '在场角色均在画面内容出现', 'WARN' if weak else 'PASS'))
    miss = [s['no'] for s in shots if not s['f'].get('目的') or not s['f'].get('转场')]
    res.append(('目的+转场', '缺:' + str(miss) if miss else '全有', 'FAIL' if miss else 'PASS'))
    return res


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--list':
        for i, n in enumerate(NAMES, 1):
            print(f'{i}. {n}')
        sys.exit(0)
    r = run(sys.argv[1])
    print('| 检查项 | 结果 | 判定 |')
    print('|---|---|---|')
    n_fail = sum(1 for _, _, c in r if c == 'FAIL')
    for a, b, c in r:
        print(f'| {a} | {b} | {c} |')
    print(f'\nFAIL {n_fail} 项 / 共 {len(r)} 项')
    sys.exit(1 if n_fail else 0)
