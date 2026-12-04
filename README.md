# anime-storyboard-generator

**把一段小说 / 剧本原文，转成一套能直接开工的 AI 漫剧分镜生产包：13 个板块的全量稿 + 一份每块带复制按钮的离线 HTML。**

面向 AI 漫剧、动态漫、小说改编短片的制作流程。它不生成图片、不生成视频、不配音、不剪辑——它产出的是**你拿去喂模型的那份东西**。

> 中文文档为主。English summary at the bottom.

---

## 它解决什么问题

大多数人用 AI 做漫剧，卡在同一处：**原文写得热闹，一喂模型就崩**——人物每镜换脸、镜头越轴、台词比嘴快、道具上一镜在手里下一镜在地上。

这个技能把"写分镜"拆成 13 个必须逐块填满的板块，并且给每一镜配一份**只含 6 段的生成指令**（主体 / 空间 / 镜头 / 首帧 / 禁止 / 时长），把"导演怎么想"和"模型怎么吃"分开。

产出两份，同一轮给：

| 份 | 文件 | 用途 |
|---|---|---|
| A 全量稿 | `<题材>_全量.md` | 看流程、审、逐块改。13 板块全量，每镜 20/18 字段 + 生成指令 |
| B 一键复制页 | `<题材>_一键复制.html` | 单文件离线，每块一个复制按钮，直接粘到出图 / 配音 / 视频工具 |

---

## 四步用法

**⓪ 先定两件事**：角色图布局（六宫格 / 三视图 / 混排 / 已有素材）、美术风格（指定或从跨类别候选里挑）。

**① 你给原文 → 它给四样**：原文哪里有问题、人物谁是谁什么关系、这一场怎么拍、几镜几秒。

**② 你点头 → 它给提示词和声音**：全片风格、每个角色的参考图提示词、每个角色的声音设定、场景与道具提示词。

**③ 图有了 → 它给分镜脚本**：每镜景别、机位、光、画面内容、台词、时长，加一版能直接粘给模型的 6 段指令。

**④ 片出来 → 它给风险表**：哪几镜容易崩、崩了怎么换（拆镜 / 换角度 / 遮挡）。

---

## 13 个板块

| # | 板块 | 产出 |
|---|---|---|
| 零 | 开局操作卡 | 四步说明，不计入板块数 |
| 一 | 原文诊断 | 六维诊断表（叙述瑕疵 / 视角 / 节奏 / 台词 / 合规 / 可拍性） |
| 二 | 剧情分析 | 11 维度，每条带原文证据 + 落地映射 |
| 三 | 角色识别及关系网络 | 识别清单 / 称谓映射 / 关系网络 / 空间站位 / 矛盾点 / 群演清单 |
| 四 | 画面调度 | 纯文学段落的空间与走位设计 |
| 五 | 剧本时长 | 事件切分表 / 总时长 / 拆分方案 / 前因补全 |
| 六 | 美术风格 | 图片提示词 + 视频提示词 + 负面基线 + 表演基调 |
| 七 | 角色参考图 | 每角色一整块可复制提示词（六宫格或三视图） |
| 八 | 角色音色 | 六维声音肖像 + 配音平台速用 |
| 九 | 场景参考图 | 重复场景双视图；一次性场景只给环境块 |
| 十 | 道具参考图 | 四宫格四视角 + 负面 |
| 十一 | 脚本 | 逐镜 20/18 字段 + 生成指令 6 段 |
| 十二 | 自然语言编译 | 结构化版 + 编译版五段（可直接喂视频模型） |
| 十三 | 崩坏预警 | G 分级表 / 高危配额 / 风险点 / 降级备选 / 走片三问 |

---

## 安装

技能是纯文本 + 两个 Python 脚本，无第三方依赖（标准库即可）。

**Claude Code / 兼容 Skills 的客户端**：

```bash
git clone https://github.com/<your-name>/anime-storyboard-generator.git
mkdir -p ~/.claude/skills
cp -r anime-storyboard-generator ~/.claude/skills/
```

**豆包 / 其它支持 `SKILL.md` 的运行时**：把整个目录放进该运行时的 `skills/` 目录（通常是 `~/.doubao/agent_mode/workspace/.user_skills/`）。

装好后对它说："用 anime-storyboard-generator，我给你一段原文。" 首次会先给开局操作卡。

---

## 自带校验脚本

不需要 GPU、不需要联网：

```bash
# 1) 分镜检查：时长闭合 / 字段齐 / 台词落点 / 熵 / 末帧锚 / 否定动作 / 时间态 / 光位 / 手部配额 / 暗光占比 …
python3 scripts/validate_script.py <你的分镜稿.md>
# 退出码 1 = 有 FAIL，先修稿再出片

# 2) 一键复制页生成
python3 scripts/build_copy_html.py <全量稿.md> <输出.html> "<页面标题>"

# 3) 复制页审查（结构 / 洁净 / 内容 / 可用 四类，含角色块重复、图风重复、标题标记）
python3 scripts/audit_copy_html.py <输出.html> <全量稿.md>
# 退出码 1 = 有 FAIL，不得交付
```

`validate_script.py` 会自己从 `【板块十一】` 切到 `【板块十二】`，只读脚本区。

---

## 仓库结构

```
.
├── SKILL.md                 # 技能主文件（规则、模板、13 板块定义）
├── references/              # 47 份方法论与参数表（风格库 / 导演 / 音色 / 调度 / 账本 …）
├── assets/                  # 输入模板
├── scripts/
│   ├── validate_script.py   # 分镜机械校验器（20 项，fail-closed）
│   ├── build_copy_html.py   # 全量稿 → 一键复制页
│   ├── audit_skill.py       # 技能自身契约自审（15 项）
│   └── audit_copy_html.py   # 复制页交付前审查器
└── examples/
    ├── 陆砚礼_12镜全量_v1.0.44.md      # 古装权谋示例（12 镜 / 30 秒 / 3 角色 / 1 场景 / 3 道具）
    └── 陆砚礼_一键复制_v1.0.44.html    # 同上的复制页（26 块，26 个复制按钮）
```

示例可直接在浏览器打开，看"最终交付长什么样"。

---

## 版本

当前 **v1.0.47**（2026-12-04）。迭代记录见 `references/iteration-history.md`。

近几版方向：v1.0.35 产出质量技术层 → v1.0.36 叙事闭合 → v1.0.37 生成态分离 → v1.0.38 回归基线 → v1.0.39 板块顺序（关系先于调度）→ v1.0.40 开局操作卡 → v1.0.41 布局与风格交互 → v1.0.42 双份交付 → v1.0.43 三轮审查 → v1.0.44 复制页块内容自检 → v1.0.45 口径归零与全量同步门禁 → v1.0.46 剥离内置迭代管理系统 → **v1.0.47 校验器 v2 fail-closed**（字段名白名单/编号连续/30秒上限/光位可解析/末镜结尾状态/在场提示，14→20 项）。

---

## 许可（分层）

| 范围 | 许可 |
|---|---|
| `scripts/*.py` | MIT，见 [LICENSE](LICENSE) |
| `SKILL.md`、`references/*.md`、`examples/*` | CC BY-NC-SA 4.0，见 [LICENSE-DOCS](LICENSE-DOCS) |

文档部分选择非商业 + 相同方式共享，是因为技能正文里包含大量判定阈值与参数表；这些是作者长期跑测调出来的，允许学习、允许改自用，不允许打包成付费课程或 SaaS 再卖。代码部分 MIT，随便用。

`SKILL.md` 内"禁止再分发、蒸馏或训练"一句，指**禁止把规则集用于模型训练或商业再分发**，与 `LICENSE-DOCS` 的非商业条款一致；两者冲突时以 LICENSE 文件为准。

---

## 它做不到什么

- 不出图、不出片、不配音、不剪辑——这些仍要你在图片 / 视频 / 配音平台完成。
- 不保证一次抽卡就过。它给的是"降崩坏概率 + 崩了怎么换"，不是"绝不崩"。
- 长片要拆集：单条脚本默认 ≤30 秒，超过按事件切分拆成多集。
- 分镜质量依赖原文质量。原文缺动作、缺因果，它会先给诊断让你补，不会硬编。

---

## English summary

A Claude-style skill that turns a chunk of fiction/script into a production-ready AI motion-comic storyboard package: a 13-section full document plus an offline, one-click-copy HTML page (one block per asset/shot). It outputs text only — no image, video, audio, or editing. Scripts are stdlib-only; `validate_script.py` mechanically checks timing, field completeness, dialogue load, hand-shot quota, dark-shot ratio, and more.

License: MIT for `scripts/`, CC BY-NC-SA 4.0 for docs and examples.
