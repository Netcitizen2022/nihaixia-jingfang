#!/usr/bin/env python3
"""闸门 F 的判定工具：判定「讲义未涉及」之前先跑这个。

用法：
    python3 scripts/retrieve.py 口苦 小柴胡汤
    python3 scripts/retrieve.py --quiet 真武汤     # 只输出结论
    python3 scripts/retrieve.py --per-file 4 桂枝汤  # 调整每文件展示上限

行为：
    - 优先在 modules/、cases/ 中检索，其次检索 references/ 与 SKILL.md
    - 按文件分组输出 文件:行号 + 命中行（截断 80 字），避免 SKILL.md 目录挤占正文展示位
    - 内置轻量繁简归一（常见中医用字），避免漏检讲义中残留的繁体写法
    - 末尾给出结论行，供闸门 F 直接引用

判读规则（与 SKILL.md 闸门 F 一致）：
    全部关键词命中 0  → 可判定「讲义未涉及」
    任一关键词命中>=1 → 必须先读完命中处再回答
    仅命中无关段落    → 说「检索到 N 处，但均不涉及该问题」

注意：本脚本只做关键词召回，不判定条文号。引用条文号一律走
references/条文号对照表_宋本_v2_20261201.md（modules 标题里的
「条文N」是讲稿顺序号，不是宋本号）。
"""
import sys
import os
import glob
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
})


def norm(text: str) -> str:
    return text.translate(TRAD_TO_SIMP)


def search(kw: str, width: int = 80):
    kw_n = norm(kw)
    grouped = OrderedDict()
    total = 0
    for path in TARGETS:
        if not os.path.exists(path):
            continue
        rel = os.path.relpath(path, ROOT)
        file_hits = []
        with open(path, encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f, 1):
                if kw_n in norm(line):
                    file_hits.append((i, line.strip()[:width]))
        if file_hits:
            grouped[rel] = file_hits
            total += len(file_hits)
    return grouped, total


def parse_args(argv):
    quiet = False
    per_file = 2
    max_files = 8
    kws = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--quiet":
            quiet = True
        elif a == "--per-file" and i + 1 < len(argv):
            per_file = max(1, int(argv[i + 1]))
            i += 1
        elif a == "--max-files" and i + 1 < len(argv):
            max_files = max(1, int(argv[i + 1]))
            i += 1
        elif not a.startswith("--"):
            kws.append(a)
        i += 1
    return kws, quiet, per_file, max_files


def main():
    kws, quiet, per_file, max_files = parse_args(sys.argv[1:])
    if not kws:
        print(__doc__)
        return 2

    grand_total = 0
    for kw in kws:
        grouped, kw_total = search(kw)
        grand_total += kw_total
        if not quiet:
            print(f"\n=== {kw} === {kw_total} 处（分布于 {len(grouped)} 个文件）")
            items = list(grouped.items())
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

    print("\n" + "-" * 40)
    if grand_total == 0:
        print(f"结论：全部关键词（{len(kws)} 个）命中 0 处 → 可按闸门 F 判定「讲义未涉及」。")
        print("下一步：按闸门 E 补外部来源，并标注「来自网络/通用知识，非倪海厦本人观点」。")
    else:
        print(f"结论：合计命中 {grand_total} 处 → 不得直接说「没有」，先读命中处再作答。")
        print("若读完确认均不涉及该问题，则表述为「检索到 N 处，但均不涉及该问题」。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
