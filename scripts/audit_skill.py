# -*- coding: utf-8 -*-
"""anime-storyboard-generator 行为契约自审器 v1
只读，不改技能。检查"技能写的是什么"与"agent 读了会怎么做"之间是否自洽。
用法: python3 audit_skill.py <技能目录>
退出码: 0=全 PASS；1=有 FAIL
"""
import os, re, sys, glob

SKILL_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8").read()
L = S.split("\n")
INV = open(os.path.join(SKILL_DIR, "references/invariants_index.md"), encoding="utf-8").read()
res = []


def add(name, ok, detail):
    res.append((name, "PASS" if ok else "FAIL", detail))


# 1 板块标题序列
CN = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二", "十三"]
heads = re.findall(r"^【板块([一二三四五六七八九十]+)】([^\n（(]*)", S, re.M)
seq = [h[0] for h in heads]
add("板块标题数=13", len(heads) == 13, f"实际 {len(heads)} 个：{'/'.join(seq)}")
add("板块编号连续", seq == CN[: len(seq)], f"期望 {'/'.join(CN)}")

# 2 板块序：权威名
CANON = dict(zip(CN, ["原文诊断", "剧情分析", "角色识别", "画面调度", "剧本时长", "美术风格",
                      "角色参考图", "角色音色", "场景参考图", "道具参考图", "脚本", "自然语言编译", "画面崩坏"]))
bad = []
for num, name in heads:
    exp = CANON.get(num, "")
    if exp and exp[:2] not in name:
        bad.append(f"板块{num} 应为{exp}，实为{name.strip()[:14]}")
add("板块名与编号对应", not bad, "；".join(bad) if bad else "13 项一致")

# 3 输出顺序/图示 里的旧序（调度=三、角色=四）
old = []
for i, l in enumerate(L, 1):
    if re.search(r"[③3][\.、]?\s*\**画面调度", l) or re.search(r"[④4][\.、]?\s*\**角色识别", l):
        old.append(f"L{i}")
add("无旧序（③调度/④角色）", not old, ("命中 " + "、".join(old)) if old else "未发现")

# 4 字段数声明
LIVE = "\n".join(l for l in L if "历史版本" not in l)
f1 = set(re.findall(r"镜头1[^。\n]{0,24}?(\d+)\s*(?:个)?字段", LIVE))
f2 = set(re.findall(r"镜头2起[^。\n]{0,24}?(\d+)\s*(?:个)?字段", LIVE))
add("镜头1字段数声明唯一=20", f1 == {"20"}, f"文中出现 {sorted(f1)}")
add("镜头2起字段数声明唯一=18", f2 == {"18"}, f"文中出现 {sorted(f2)}")

# 5 20 条致命 R 编号 vs 权威表
def fatal(text, marker):
    line = next((l for l in text.split("\n") if marker in l), "")
    return re.findall(r"R-(\d{2,3})\s*([^\s／/、，,。）)]{2,12})", line)

sk_f = fatal(S, "条致命（违反即返工）")
inv_f = fatal(INV, "镜1四禁／")
add("致命规则条数=20", len(sk_f) == 20 and len(inv_f) == 20, f"SKILL {len(sk_f)}／权威 {len(inv_f)}")
diff = [f"{a[0]}:{a[1]}≠{b[0]}:{b[1]}" for a, b in zip(sk_f, inv_f) if a[0] != b[0]]
add("致命规则编号与权威表一致", not diff, "；".join(diff[:4]) if diff else "20 条逐位一致")

# 6 八域条数声明
claim = dict(re.findall(r"\*\*([WVM RFSPC]) [^*]*（(\d+) 条）", S.replace("**", "**")))
claim = {}
for m in re.finditer(r"\*\*([WVM RFSPC])[^*]{0,10}\*\*（(\d+) 条）", S):
    claim[m.group(1)] = int(m.group(2))
real = {}
for d in re.findall(r"^###\s*R-\d{2,3}｜([^｜]+)｜", INV, re.M):
    real[d] = real.get(d, 0) + 1
NAME2K = {"世界状态": "W", "视角空间": "V", "计量": "M", "引用资产": "R", "格式结构": "F",
          "流程审片": "P", "风格质感": "S", "编译": "C"}
mismatch = [f"{k}:{v}≠{real.get(n, '?')}" for n, c in real.items()
            for k, v in claim.items() if NAME2K.get(n) == k and v != c]
add("八域条数与权威表一致", not mismatch,
    "；".join(mismatch) if mismatch else f"实际合计 {sum(real.values())} 条")

# 7 版本三处一致
d = re.search(r"当前版本v?(\d+\.\d+\.\d+)", S)
v = re.search(r"最新版本：\*\*([\d.]+)\*\*", S)
c = re.search(r"快速检查清单[^\n]*当前 v?([\d.]+)", S)
c_ok = bool(c) or "以版本区为准" in S
add("版本三处一致", bool(d and v) and c_ok and d.group(1) == v.group(1),
    f"description={d.group(1) if d else '-'}／版本区={v.group(1) if v else '-'}／清单={'以版本区为准' if not c else c.group(1)}")

# 8 引用完整性 + 孤儿
flat = set(re.findall(r"((?:references|assets)/[^)\s]+?\.(?:md|py|json|txt))", S))
missing = [f for f in flat if not os.path.exists(os.path.join(SKILL_DIR, f))]
add("引用文件全部存在", not missing, "；".join(missing) if missing else f"{len(flat)} 个引用均可解析")
disk = {p for p in glob.glob(os.path.join(SKILL_DIR, "references/*.md")) +
        glob.glob(os.path.join(SKILL_DIR, "assets/*"))}
used = {os.path.join(SKILL_DIR, f) for f in flat}
orphan = sorted(os.path.basename(p) for p in disk - used)
add("无未被引用的参考文件", not orphan, "；".join(orphan) if orphan else "无孤儿")

# 9 校验器项数与文档声明（以 --list 为准）
import subprocess
lst = subprocess.run([sys.executable, os.path.join(SKILL_DIR, "scripts/validate_script.py"), "--list"],
                     capture_output=True, text=True).stdout
n_checks = len([x for x in lst.splitlines() if re.match(r"^\d+\.", x)])
claims = set(re.findall(r"校验器[^\n]{0,80}?(\d+) 项", LIVE))
add("校验器项数与 --list 一致", (not claims) or claims == {str(n_checks)},
    f"--list 实际 {n_checks} 项／文档硬编码 {sorted(claims) if claims else '未硬编码（以 --list 为准）'}")

# 10 模板围栏内规则文本泄漏量
inside, inb = [], False
for i, l in enumerate(L, 1):
    if l.strip().startswith("```"):
        inb = not inb
        continue
    if inb and re.search(r"^【板块", l) is None:
        inside.append(l)
leak = [l for l in inside if ("⚠️" in l) or re.search(r"v\d\.\d", l)]
add("输出模板内规则文本≤20%", len(leak) / max(len(inside), 1) <= 0.20,
    f"模板内 {len(inside)} 行，其中 {len(leak)} 行含⚠️或版本号（{len(leak)*100//max(len(inside),1)}%）")

# 11 板块总数口径混用
live = "\n".join(l for l in L if "历史版本" not in l and "已废止" not in l and "残留" not in l)
cnt = {n: len(re.findall(rf"{n}\s*个?板块", live)) for n in ("11", "12", "13")}
add("板块总数口径只保留 13", cnt["11"] == 0 and cnt["12"] == 0,
    f"11板块×{cnt['11']}／12板块×{cnt['12']}／13板块×{cnt['13']}（含历史版本区正常引用）")

print("| 检查项 | 判定 | 证据 |")
print("|---|---|---|")
for n, st, dt in res:
    print(f"| {n} | {st} | {dt} |")
f = sum(1 for _, s, _ in res if s == "FAIL")
print(f"\nFAIL {f} 项 / 共 {len(res)} 项")
sys.exit(1 if f else 0)
