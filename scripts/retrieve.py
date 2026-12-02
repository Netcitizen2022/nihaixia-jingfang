#!/usr/bin/env python3
"""闸门 F 的判定工具：判定「讲义未涉及」之前先跑这个。

用法：
    python3 scripts/retrieve.py 口苦 小柴胡汤
    python3 scripts/retrieve.py --quiet 真武汤     # 只输出结论

行为：
    - 在 SKILL.md / modules/ / cases/ 中检索每个关键词
    - 输出 文件:行号 + 命中行（截断 80 字）
    - 末尾给出结论行，供闸门 F 直接引用

判读规则（与 SKILL.md 闸门 F 一致）：
    全部关键词命中 0  → 可判定「讲义未涉及」
    任一关键词命中>=1 → 必须先读完命中处再回答
    仅命中无关段落    → 说「检索到 N 处，但均不涉及该问题」

注意：本脚本只做关键词召回，不判定条文号。引用条文号一律走
references/条文号对照表_宋本_v2_20261201.md（modules 标题里的
「条文N」是讲稿顺序号，不是宋本号）。
"""
import sys, os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = [os.path.join(ROOT, "SKILL.md")] + sorted(
    glob.glob(os.path.join(ROOT, "modules", "*.md"))
) + sorted(glob.glob(os.path.join(ROOT, "cases", "*.md")))

def search(kw, limit=6, width=80):
    hits = []
    for path in TARGETS:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f, 1):
                if kw in line:
                    hits.append((os.path.relpath(path, ROOT), i, line.strip()[:width]))
    return hits

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quiet = "--quiet" in sys.argv
    if not args:
        print(__doc__)
        return 2
    total = 0
    for kw in args:
        hits = search(kw)
        total += len(hits)
        if not quiet:
            print(f"\n=== {kw} === {len(hits)} 处")
            for p, i, t in hits[:6]:
                print(f"  {p}:{i}  {t}")
            if len(hits) > 6:
                print(f"  …另有 {len(hits)-6} 处")
    print("\n" + "-" * 40)
    if total == 0:
        print(f"结论：全部关键词（{len(args)} 个）命中 0 处 → 可按闸门 F 判定「讲义未涉及」。")
        print("下一步：按闸门 E 补外部来源，并标注「来自网络/通用知识，非倪海厦本人观点」。")
    else:
        print(f"结论：合计命中 {total} 处 → 不得直接说「没有」，先读命中处再作答。")
        print("若读完确认均不涉及该问题，则表述为「检索到 N 处，但均不涉及该问题」。")
    return 0

if __name__ == "__main__":
    sys.exit(main())
