# 倪海厦skill · 经方中医 AI

把倪海厦（1954–2012）的人纪讲义体系整理成可被 AI Agent 调用的 skill：伤寒论、金匮要略、黄帝内经、神农本草经、针灸、医案，以及天纪、梁冬对话、扶阳论坛、仲景心法、斯坦福演讲、易筋经等外围材料。

适用于支持 skill 机制的 Agent（Claude Code、DeepSeek Harness 等）。本仓库是 [jangviktor-web/nihaixia](https://github.com/jangviktor-web/nihaixia) 衍生版的重建整理版，遵循 Mulan PSL-2.0。

## 覆盖范围

| 主题 | 内容 | 规模 |
|---|---|---|
| 伤寒论 | 宋本 398 条原文；人纪讲稿逐条覆盖宋本 1–116、118、124–262；缺失 142 条（117、119–123 及 263–398）由 `modules/15` 分层补齐（严格区隔倪师要点与外部经方注释） | `modules/01`、`02`、`13`、`15` |
| 金匮要略 | 23 篇，按 1–23 正序 | `modules/04_jingui.md` |
| 黄帝内经 | 72 篇（`08` 53 篇详注 ＋ `08b` 21 篇＝顶部 3 篇含 2 对照篇＋完整版 18 篇） | `modules/08`、`08b` |
| 神农本草经 | 374 味（`09` 收录 349 条／净 345 味 ＋ `09b` 补遗 29 味） | `modules/09`、`09b` |
| 针灸 | 十二经逐穴、补泻、禁忌；禁针穴清单 | `modules/09`、`09b` |
| 医案 | 330 条现存独立医案（321 条 `###` ＋ 9 条 `##`；原集编号至 351，缺号约 232，属节选）＋ 245 例分类医案（6 模块） | `modules/03_yian.md`、`cases/` |
| 闭门课与外围 | 六大重病闭门课＋7堂弟子课（含渐冻症）；《天纪》体系补编（64卦全，据公开笔记/思维导图整理，非逐字稿）；汉唐文章26篇＋诊疗日志22篇＋HT丸剂编目；梁冬对话；扶阳论坛/仲景心法/斯坦福/易筋经（摘录） | `modules/06`、`07`、`10`–`12`、`14`、`16`、`17` |
| 外部对照参考（闸门 E） | 伤寒论桂林古本/康平本对照、温病派经典原文对照、毒性药材药典安全参考（闸门 D）、人纪弟子与门人讲义汇编 | `references/` |

正文库合计 **33 个文件**（18 个 `modules/` ＋ 6 个 `cases/` ＋ 9 个 `references/`，不含 `research/`），共 **50,355 行 / 1,954,278 字符**。

## 目录结构

```
SKILL.md                    主文件：检索索引、Step 0 六闸门、回答工作流、心智模型、诚实边界
modules/                    18 个讲义与补编模块（01–04、06–17，含 08b/09b）
references/                 宋本 398 条原文、条文号对照表、六经辨证诊断公式、讲义内部矛盾清单、版本/温病/毒性药材/门人外部对照参考、研究素材
cases/                      245 例分类医案（6 模块）
scripts/retrieve.py         全文检索（正文优先：modules → cases → references → SKILL.md）
scripts/verify_clause.py    条文号解析与查证（含中文数字，--find / --list）
CHANGELOG.md                版本变更记录
```

## 安装

**Claude Code**：把整个目录放到 `~/.claude/skills/nihaixia/`。

**DeepSeek Harness**：放到 `~/.dsh/skills/nihaixia/`，或软链到本地目录：

```bash
ln -s /path/to/this/repo ~/.dsh/skills/nihaixia
```

skill 内部按相对路径引用 `modules/`、`references/`、`cases/`，目录结构不要拆开。

## 用法

- 问具体症状或方剂：按六经辨证给方向、出处与适用条件；四诊缺三项以上只给方向，不给方剂与剂量。
- 学术讲解：可给经方组成与倪师常用量，标注出处（宋本号）。
- 个人健康提问：受 Step 0 闸门约束，不给个人化可执行剂量，必须提示面诊。
- 急症（言语含糊、单侧无力等）：先就医，不推荐方药。

检索脚本：

```bash
python3 scripts/retrieve.py 真武汤 少阴
python3 scripts/verify_clause.py 257
python3 scripts/verify_clause.py --find 真武汤
```

## 评测

`evals/` 含 31 题回归集（v1.3，满分 62），覆盖六经定位、闸门与诚实度。该目录**不入库**（个人测试数据），保留在本地。

## 安全边界

- 不给可抓药的具体剂量；毒性药材另有限制。
- 不用倪海厦观点否定现代急救与影像检查。
- 身体不适必须先给就医提醒，再谈学术。

## 版本

当前 v2.6.4（2026-12-12）：新增「医师模式」（持证中医师身份例外），description 单行化（740→178 字符、补 NOT 排除），expression_style.md 移入 references/、医师使用说明移出个人资料、备份归档；v2.6.3（2026-12-11）：新增 `references/舌象判读协议.md`（五维四区／三态／A-B-C 强度／肝郁边界）并接线 SKILL 与诊断公式；v2.6.2：药典 2025 版断言联网核实全部属实（6385 种／一部 3069 种／2025-10-01 施行），module 17 补「外部核验记录」（汉唐原站已易主、镜像 144 篇可交叉、HT-101／102 待补）。v2.6.1：v2.6.0 的 7 份新文件与 142 条补遗逐条复核，修正 module 15 的 4 处实质异文（274 补「脉」、301 方名、302「无证」、321「可下之」）并补「方剂剂量未核」声明，统一 modules/07「六大重病」正文口径，257 悬案在新旧文档间同步，「天纪完整版」改称「体系补编」。v2.6.0：补齐 6 大语料缺口（+20.2 万字符）与 4 处统计口径实测修订；v2.5.6 失眠速查纠错与检索脚本修复。详见 [CHANGELOG.md](CHANGELOG.md)。

## 维护

- 本仓库的源就是本地目录（已初始化为 git 仓），改完直接 `git add/commit/push`，不要再从 `/tmp` 克隆搬运文件。
- 个人资料由 `.gitignore` 排除：`AGENTS.md`、`project-instructions.md`、`*.docx`、`交接文档*`、`待填清单*`、`观察期*`、`evals/`、`*.bak.*`。
- 推送前先 `git status` 确认无遗漏、`git pull --rebase` 避免分叉；SKILL.md 的 frontmatter 不含 version 字段，版本号以 `CHANGELOG.md` 为准。

### 多模型/多会话并发约定

同一时间只允许一个会话写仓库。每次开始前先 `git pull --rebase`，结束前必须 `git commit` + `git push`；提交信息以版本号开头（如 `v2.5.4: ...`），版本号只在 `CHANGELOG.md` 记录。发现远端有新提交而本地未拉取时，先拉取再改，不要另起平行副本；`/tmp` 克隆、复制粘贴同步一律不用。

### 历史

2026-12-02 重建历史：`main` 从单一初始提交开始，旧历史（含上游 31 个提交）保留在 tag `pre-rebuild-20261202`。

## 许可与来源

- 许可：Mulan PSL-2.0（见 LICENSE）。
- 来源：倪海厦人纪讲义；代码与整理结构衍生自 [jangviktor-web/nihaixia](https://github.com/jangviktor-web/nihaixia) 与 [huoyalong/nihaisha-skill](https://github.com/huoyalong/nihaisha-skill)。
- 倪海厦原始讲义版权归原作者及出版方，本仓库仅作学习研究整理。
