#!/usr/bin/env python3
"""闸门 F 的判定工具：判定「讲义未涉及」之前先跑这个。

用法：
    python3 scripts/retrieve.py 口苦 小柴胡汤
    python3 scripts/retrieve.py --quiet 真武汤     # 只输出结论
    python3 scripts/retrieve.py --per-file 4 桂枝汤  # 调整每文件展示上限
    python3 scripts/retrieve.py --expand 牙松        # 同义扩展：牙/齿/龈/骨之余…
    python3 scripts/retrieve.py --context 2 牙松     # 多显示命中行之后 2 行（看上下文）
    python3 scripts/retrieve.py --near 牙,肾         # 共现：同一行同时出现两词

行为：
    - 优先在 modules/、cases/ 中检索，其次检索 references/ 与 SKILL.md
    - 按文件分组输出 文件:行号 + 命中行（截断 80 字），避免 SKILL.md 目录挤占正文展示位
    - 内置轻量繁简归一（常见中医用字），避免漏检讲义中残留的繁体写法
    - 末尾给出结论行，供闸门 F 直接引用

判读规则（与 SKILL.md 闸门 F 一致）：
    全部关键词命中 0  → 可判定「讲义未涉及」
    任一关键词命中>=1 → 必须先读完命中处再回答
    仅命中无关段落    → 说「检索到 N 处，但均不涉及该问题」

检索方法（2026-12-04 补，教训来自「牙松」漏检）：
    1. 中医词常不成词出现（讲义不说「牙松」，只说「牙齿松动」「牙为骨余」）。
       故双字词命中 0 时，自动拆单字再搜一次，并提示「拆字命中」。
    2. 讲义一行即一段，关键信息常在**相邻行**（标题在上一行）。用 --context 看上下文。
    3. 单字太宽（「牙」会命中「牙关」），用 --near 做共现收窄：--near 牙,肾。
    4. 判定「没有」前至少跑一遍 --expand。

注意：本脚本只做关键词召回，不判定条文号。引用条文号一律走
references/条文号对照表_宋本_v2_20261201.md（modules 标题里的
「条文N」是讲稿顺序号，不是宋本号）。
"""
import sys
import os
import glob
import re
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 正文优先：modules/ -> cases/ -> references/ -> SKILL.md
TARGETS = (
    sorted(glob.glob(os.path.join(ROOT, "modules", "*.md")))
    + sorted(glob.glob(os.path.join(ROOT, "cases", "*.md")))
    + sorted(glob.glob(os.path.join(ROOT, "references", "*.md")))
    + [os.path.join(ROOT, "SKILL.md")]
)

# 轻量繁简归一表（零外部依赖，覆盖常见中医术语残留繁体）
TRAD_TO_SIMP = str.maketrans({
    "傷": "伤", "陽": "阳", "陰": "阴", "湯": "汤", "脈": "脉", "氣": "气",
    "證": "证", "藥": "药", "經": "经", "補": "补", "瀉": "泻", "虛": "虚",
    "實": "实", "濕": "湿", "熱": "热", "腎": "肾", "臟": "脏", "頭": "头",
    "體": "体", "醫": "医", "針": "针", "劑": "剂", "鬱": "郁", "嘔": "呕",
    "滿": "满", "脹": "胀", "飲": "饮", "黃": "黄", "蓮": "连", "薑": "姜",
    "棗": "枣", "參": "参", "術": "术", "歸": "归", "痺": "痹", "癱": "瘫",
    "痙": "痉", "瘡": "疮", "癰": "痈", "腫": "肿", "驚": "惊", "譫": "谵",
    "語": "语", "煩": "烦", "惡": "恶", "風": "风", "溫": "温", "涼": "凉",
    "澀": "涩", "緊": "紧", "緩": "缓", "遲": "迟", "數": "数", "細": "细",
    "結": "结", "膩": "腻", "絳": "绛", "論": "论", "條": "条", "診": "诊",
    "斷": "断", "療": "疗", "發": "发", "開": "开", "闔": "阖", "樞": "枢",
    "關": "关", "竅": "窍", "脈": "脉", "營": "营", "衛": "卫", "津": "津",
    "齒": "齿", "齦": "龈", "髪": "发", "髮": "发", "啞": "哑", "瘉": "愈",
})

# 同义扩展表：一个概念在讲义里可能有多种写法。
# 用法 --expand 牙松 → 自动展开成整组词分别检索。
SYNONYMS = [
    {"牙松", "牙齿松动", "齿松", "齿摇", "牙为骨余", "骨之余", "骨余", "牙齿", "齿", "龈", "牙"},
    {"记性", "记忆", "健忘", "善忘", "肾藏志", "志气"},
    {"性欲", "房事", "阳事", "欲念", "性功能"},
    {"湿", "湿气", "湿热", "湿盛", "水湿", "痰湿", "湿邪"},
    {"口干", "口渴", "咽干", "口燥"},
    {"口苦", "咽干", "少阳"},
    {"失眠", "不寐", "不得眠", "卧不安"},
    {"乏力", "疲倦", "倦怠", "少气", "无力"},
    {"盗汗", "自汗", "汗出", "汗多"},
    {"遗精", "滑精", "精关不固"},
    {"麻木", "麻", "不仁", "触感"},
]


def norm(text: str) -> str:
    return text.translate(TRAD_TO_SIMP)


def expand(kw: str):
    """返回同义组（含原词）。命中任一组的任一词即展开整组。"""
    kw = norm(kw)
    for group in SYNONYMS:
        if kw in group:
            return sorted(group, key=len, reverse=True)
    return [kw]


def search(kw: str, width: int = 80, context: int = 0, near=None):
    kw_n = norm(kw)
    near_n = [norm(x) for x in near] if near else None
    grouped = OrderedDict()
    total = 0
    for path in TARGETS:
        if not os.path.exists(path):
            continue
        rel = os.path.relpath(path, ROOT)
        file_hits = []
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        for i, line in enumerate(lines, 1):
            line_n = norm(line)
            if kw_n not in line_n:
                continue
            if near_n and not all(x in line_n for x in near_n):
                continue
            hit = line.strip()[:width]
            ctx = ""
            if context:
                tail = []
                for j in range(i, min(i + context, len(lines))):
                    tail.append(lines[j].strip()[:width])
                if tail:
                    ctx = " ‖ " + " / ".join(tail)
            file_hits.append((i, hit + ctx))
        if file_hits:
            grouped[rel] = file_hits
            total += len(file_hits)
    return grouped, total


def parse_args(argv):
    quiet = False
    per_file = 2
    max_files = 8
    context = 0
    do_expand = False
    near = None
    kws = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--quiet":
            quiet = True
        elif a == "--expand":
            do_expand = True
        elif a == "--context" and i + 1 < len(argv):
            context = max(0, int(argv[i + 1]))
            i += 1
        elif a == "--near" and i + 1 < len(argv):
            near = [x for x in argv[i + 1].split(",") if x]
            i += 1
        elif a == "--per-file" and i + 1 < len(argv):
            per_file = max(1, int(argv[i + 1]))
            i += 1
        elif a == "--max-files" and i + 1 < len(argv):
            max_files = max(1, int(argv[i + 1]))
            i += 1
        elif not a.startswith("--"):
            kws.append(a)
        i += 1
    return kws, quiet, per_file, max_files, context, do_expand, near


def show(kw_list, quiet, per_file, max_files, context, near):
    """检索一组关键词并打印，返回 (总数, 是否有拆字兜底)。同一行只计一次。"""
    total = 0
    label = " / ".join(kw_list)
    merged = OrderedDict()
    seen = set()
    for kw in kw_list:
        grouped, _ = search(kw, context=context, near=near)
        for rel, hits in grouped.items():
            bucket = merged.setdefault(rel, [])
            for lineno, snippet in hits:
                key = (rel, lineno)
                if key in seen:
                    continue
                seen.add(key)
                bucket.append((lineno, snippet))
                total += 1
    if quiet:
        return total, False
    print(f"\n=== {label} === {total} 处（分布于 {len(merged)} 个文件）")
    items = list(merged.items())
    for rel, hits in items[:max_files]:
        print(f"  [{rel}] ({len(hits)} 处)")
        for lineno, snippet in hits[:per_file]:
            print(f"    :{lineno}  {snippet}")
        if len(hits) > per_file:
            print(f"    …本文件另有 {len(hits) - per_file} 处")
    if len(items) > max_files:
        rest_files = len(items) - max_files
        rest_hits = sum(len(h) for _, h in items[max_files:])
        print(f"  …另有 {rest_files} 个文件（共 {rest_hits} 处）")
    return total, False


def show_co(chars, quiet, per_file, max_files, context):
    """拆字＋同行共现：所有字都出现在同一行。返回 (总数, 0)。"""
    total = 0
    merged = OrderedDict()
    for path in TARGETS:
        if not os.path.exists(path):
            continue
        rel = os.path.relpath(path, ROOT)
        hits = []
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        for i, line in enumerate(lines, 1):
            line_n = norm(line)
            if not all(c in line_n for c in chars):
                continue
            snip = line.strip()[:80]
            if context:
                tail = [lines[j].strip()[:80] for j in range(i, min(i + context, len(lines)))]
                if tail:
                    snip += " ‖ " + " / ".join(tail)
            hits.append((i, snip))
        if hits:
            merged[rel] = hits
            total += len(hits)
    if not quiet:
        label = "&".join(chars) + "（同行共现）"
        print(f"\n=== {label} === {total} 处（分布于 {len(merged)} 个文件）")
        for rel, hits in list(merged.items())[:max_files]:
            print(f"  [{rel}] ({len(hits)} 处)")
            for lineno, snippet in hits[:per_file]:
                print(f"    :{lineno}  {snippet}")
            if len(hits) > per_file:
                print(f"    …本文件另有 {len(hits) - per_file} 处")
    return total, 0


def is_cjk(s: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", s))


def main():
    kws, quiet, per_file, max_files, context, do_expand, near = parse_args(sys.argv[1:])
    if not kws:
        print(__doc__)
        return 2

    grand_total = 0
    for kw in kws:
        term_group = expand(kw) if do_expand else [kw]
        total, _ = show(term_group, quiet, per_file, max_files, context, near)
        # 拆字兜底：双字以上且 0 命中时，拆成单字**并要求同行共现**再搜
        # （只拆不共现会召回 200+ 处噪声，如「牙」命中「牙关」、「松」命中「放松」）
        fallback_note = ""
        if total == 0 and len(kw) >= 2 and is_cjk(kw):
            chars = list(dict.fromkeys(kw))
            co_group = [f"{'&'.join(chars)}"]
            co_total, _ = show_co(chars, quiet, per_file, max_files, context)
            grand_total += co_total
            if co_total:
                fallback_note = (
                    f"「{kw}」整词 0 处，拆字＋同行共现命中 {co_total} 处 → "
                    "**不为 0，先读这些命中处；不得据此说「讲义未涉及」**"
                )
            else:
                grand_total += total
        else:
            grand_total += total
        if fallback_note and not quiet:
            print(f"\n  ↗ {fallback_note}")

    print("\n" + "-" * 40)
    if grand_total == 0:
        print(f"结论：全部关键词（{len(kws)} 个）命中 0 处 → 可按闸门 F 判定「讲义未涉及」。")
        print("下一步：按闸门 E 补外部来源，并标注「来自网络/通用知识，非倪海厦本人观点」。")
    else:
        print(f"结论：合计命中 {grand_total} 处 → 不得直接说「没有」，先读命中处再作答。")
        print("若读完确认均不涉及该问题，则表述为「检索到 N 处，但均不涉及该问题」。")
        if do_expand:
            print("提示：本次为 --expand 同义扩展检索，命中词已列在上面标题行。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
