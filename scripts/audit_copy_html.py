#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit_copy_html.py —— 一键复制页交付前审查器（三轮闸门用）

用法:
    python3 audit_copy_html.py <复制页.html> [全量稿.md]

输出 A 结构 / B 洁净 / C 内容 / D 可用 四类缺陷；退出码 1 = 有 FAIL，不得交付。
不依赖生成脚本，只看最终 HTML，避免"生成逻辑自证"。
"""
import re, sys, json, os

L, R = "\u3010", "\u3011"


def load(html):
    m = re.search(r"const DATA=(\[[\s\S]*?\]);const G=", html)
    if not m:
        return None, None
    return json.loads(m.group(1)), json.loads(re.search(r"const G=(\[[\s\S]*?\]);", html).group(1))


def count_md(md):
    s7 = sec(md, "七"); s9 = sec(md, "九"); s10 = sec(md, "十")
    s11 = sec(md, "十一")
    return {
        "角色": len([1 for m in re.finditer(L + "角色", s7)
                    if not s7[m.end():m.end() + 4].startswith(("提示词", "负面"))]),
        "场景": len([1 for mm in re.finditer(r"^###\s*9\.\d+.*$", s9, re.M)
                    if "无参考图" not in mm.group(0)]),
        "道具": len(re.findall(r"^###\s*10\.\d+", s10, re.M)),
        "镜": len(re.findall(L + r"镜头\d+", s11)),
    }


def sec(txt, num):
    m = None
    for p in [rf"^#+\s*{L}板块{num}{R}", rf"^{L}板块{num}{R}", rf"^#+\s*板块{num}"]:
        m = re.search(p, txt, re.M)
        if m:
            break
    if not m:
        return ""
    n = re.search(rf"^(?:#+\s*)?(?:{L}板块|板块)", txt[m.end():], re.M)
    return txt[m.start(): m.end() + n.start()] if n else txt[m.start():]


BAD_MARK = re.compile(r"^(\s*" + L + r"[^" + R + r"]*" + R + r"\s*$|\s*#{2,}\s|\s*>\s|\s*\*\*)", re.M)
BAD_TALK = re.compile(r"原样复制|一字不改|此处不重复|沿用" + L + r"|详见|见板块|以下为|如下所示|此处省略")
BAD_PLACE = re.compile(r"TBD|待补|待定|占位|xxx|XXX|……|\.\.\.|（略）")
BAD_VER = re.compile(r"v1\.\d+\.\d+|v4\.\d+")

FAILS, WARNS = [], []


def fail(c, t, d=""):
    FAILS.append((c, t, d))


def warn(c, t, d=""):
    WARNS.append((c, t, d))


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    hp = sys.argv[1]
    html = open(hp, encoding="utf-8").read()
    data, groups = load(html)
    if data is None:
        fail("A0", "无法解析 DATA（页面结构损坏）")
        report(); return

    md = open(sys.argv[2], encoding="utf-8").read() if len(sys.argv) > 2 else ""
    cnt = count_md(md) if md else {}
    g8 = sum(1 for x in data if x["g"] == "八")
    g2 = sum(1 for x in data if x["g"] == "二")
    g3 = sum(1 for x in data if x["g"] == "三")
    g4 = sum(1 for x in data if x["g"] == "四")
    g6 = sum(1 for x in data if x["g"] == "六")

    # A 结构
    expect = 1 + g2 + g3 + g4 + 1 + g6 + 1 + g8 + 1
    if len(data) != expect:
        fail("A1", f"块数与分组不符：总 {len(data)}，按分组应为 {expect}")
    if md:
        for k, v in cnt.items():
            got = {"角色": g2, "场景": g3, "道具": g4, "镜": g8}[k]
            if got != v:
                fail("A2", f"{k}块数 {got} ≠ 全量稿 {v}")
    if len(groups) != len({x["g"] for x in data}):
        fail("A3", f"导航组数 {len(groups)} ≠ 实际分组 {len({x['g'] for x in data})}")
    if "已复制" not in html or "navigator.clipboard" not in html:
        fail("A4", "复制逻辑缺失")

    # B 洁净 / C 内容
    for i, it in enumerate(data):
        c = it["code"]
        if not it["t"].strip():
            fail("B0", f"第{i+1}块标题为空")
        if len(c) < 80:
            fail("B1", f"「{it['t']}」过短 {len(c)} 字符（疑似抽取残缺）")
        cmark = c
        if it["g"] == "九":
            cmark = re.sub(rf"^{L}(?:全片风格|镜头\d+){R}.*$", "", c, flags=re.M)
        m = BAD_MARK.search(cmark)
        if m:
            fail("B2", f"「{it['t']}」残留结构标记：{m.group(0).strip()[:30]}")
        t = BAD_TALK.search(c)
        if t:
            fail("B3", f"「{it['t']}」含指令话术：{t.group(0)}")
        p = BAD_PLACE.search(c)
        if p:
            fail("B4", f"「{it['t']}」含占位符：{p.group(0)}")
        v = BAD_VER.search(c)
        if v:
            fail("B5", f"「{it['t']}」含版本号：{v.group(0)}")
        if it["g"] == "八":
            if len(c) > 260:
                fail("C1", f"「{it['t']}」分镜块 {len(c)} 字符，超生成态上限（应 ≤180 正文字 + 少量标签）")
            if not re.search(r"主体|画面主体|空间|镜头|禁止|时长", c):
                fail("C2", f"「{it['t']}」缺生成态六段要素")
        if it["g"] == "九":
            if f"{L}全片风格{R}" not in c:
                fail("C5", f"「{it['t']}」缺全片风格头")
            for k in range(1, g8 + 1):
                if f"{L}镜头{k}{R}" not in c:
                    fail("C5", f"「{it['t']}」缺镜头 {k}")
        if it["g"] == "二" and not re.search(r"负面|不要|禁止|避免|无文字", c):
            warn("C3", f"「{it['t']}」角色块无负面约束")
        if it["g"] in ("三", "四") and not re.search(r"负面|不要|禁止|避免", c):
            warn("C4", f"「{it['t']}」场景/道具块无负面约束")

    # D 可用
    for it in data:
        if L in it["t"] or R in it["t"]:
            fail("B6", f"「{it['t']}」标题含结构标记【】")
    ch = [x["code"] for x in data if x["g"] == "二"]
    for i in range(len(ch)):
        for j in range(i + 1, len(ch)):
            if ch[i] == ch[j]:
                fail("C6", f"角色块 {i+1} 与 {j+1} 内容完全相同（人设未抽入）")
    for it in data:
        if it["g"] == "三":
            head = it["code"].split("\n")[0]
            if head and it["code"].count(head) > 1:
                fail("C7", f"「{it['t']}」全片图风重复拼接")
    if "</script>" in "".join(x["code"] for x in data):
        fail("D1", "块内容含 </script>，会破坏页面")
    if "btn.className" not in html or "card" not in html:
        fail("D2", "卡片样式缺失")
    if len(html.encode()) > 3_000_000:
        warn("D3", f"页面 {len(html.encode())//1024} KB，移动端打开偏慢")

    print(f"块数 {len(data)}｜分组 {len(groups)}｜镜 {g8}｜角色 {g2}｜场景 {g3}｜道具 {g4}｜音色 {g6}")
    report()


def report():
    for c, t, d in FAILS:
        print(f"[FAIL {c}] {t}")
    for c, t, d in WARNS:
        print(f"[WARN {c}] {t}")
    print(f"\n合计 FAIL {len(FAILS)}｜WARN {len(WARNS)}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
