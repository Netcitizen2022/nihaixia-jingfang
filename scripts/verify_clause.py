#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""伤寒论条文核对器 —— 按宋本号查原文，或按关键词反查条文号。

用法：
    python3 scripts/verify_clause.py 316          查第316条原文
    python3 scripts/verify_clause.py 316 317 398  查多条
    python3 scripts/verify_clause.py 条文316      容忍「条文」前缀与中文数字
    python3 scripts/verify_clause.py --find 真武汤   反查：哪些条含「真武汤」
    python3 scripts/verify_clause.py --list        列出全部398条的首句

为什么要有这个脚本：
    讲稿号（modules/ 里的「条文N」）是讲课顺序号，与宋本号错位且偏移量不固定
    （讲稿2=宋本2，讲稿10=宋本7，讲稿21=宋本17，讲稿129=宋本116）。
    凭记忆写宋本号必然出错，一律查这里。

数据源：references/伤寒论_宋本398条原文_20261201.md
        维基文库宋本，2026-12-01 取回。方剂剂量未校订，不可用于剂量核对。
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "references" / "伤寒论_宋本398条原文_20261201.md"

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def cn_to_int(s):
    """把 316 / 三一六 / 三百九十八 之类的写法转成 int；解析不了的返回 None（由调用方报错，绝不猜）。

    设计约束：宁可报「无法识别」，也不静默丢掉数量级。旧实现里「二十」被读成 2、
    「一百二十」被读成 12、「三百零六」被读成 36，都是因为按逐位拼数字而丢掉了十/百位。
    """
    s = s.strip()
    s = re.sub(r"^第", "", s)
    s = re.sub(r"[条文号()（）【】\s]", "", s)
    if not s:
        return None
    if s.isdigit():
        return int(s)

    def unit(ch):
        v = CN_NUM.get(ch)
        return v if v is not None and v < 10 else None

    # 百位：三百九十八 / 二百零五 / 一百 / 三百六（不认这种写法，返回 None）
    if "百" in s:
        head, _, rest = s.partition("百")
        h = unit(head) if head else 1
        if h is None:
            return None
        if rest == "":
            return h * 100
        if rest.startswith("零"):
            rest = rest[1:]
            u = unit(rest)
            return h * 100 + u if u is not None else None
        if "十" in rest:
            t, _, u = rest.partition("十")
            t = unit(t) if t else 1
            if t is None:
                return None
            if u == "":
                return h * 100 + t * 10
            uu = unit(u)
            return h * 100 + t * 10 + uu if uu is not None else None
        # 「三百六」口头可指 360 也可指 306，歧义不猜
        return None

    # 十位：十 / 十二 / 三十 / 三十二
    if "十" in s:
        a, _, b = s.partition("十")
        if a == "":
            a = 1
        else:
            a = unit(a)
            if a is None:
                return None
        if b == "":
            return a * 10
        bb = unit(b)
        return a * 10 + bb if bb is not None else None

    # 纯逐位：三一六 -> 316（这是讲稿号/条号常见的口语写法）
    if all(unit(ch) is not None for ch in s):
        return int("".join(str(unit(ch)) for ch in s))

    return None


def load():
    if not DATA.exists():
        sys.exit(f"找不到数据文件：{DATA}\n请确认 references/ 下的宋本原文还在。")
    items = {}
    for line in DATA.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d{1,3})\.\s+(.*)$", line)
        if m:
            items[int(m.group(1))] = m.group(2).strip()
    if len(items) != 398:
        sys.exit(f"数据文件异常：解析到 {len(items)} 条，应为 398 条。")
    return items


def show(items, n):
    if not (1 <= n <= 398):
        print(f"宋本号 {n} 越界（1-398）")
        return False
    print(f"[宋本{n}] {items.get(n, '【缺】')}")
    return n in items


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 0

    items = load()

    if args[0] == "--list":
        for n in range(1, 399):
            t = items[n]
            print(f"{n:>3}. {t[:34]}{'…' if len(t) > 34 else ''}")
        return 0

    if args[0] in ("--find", "-f"):
        if len(args) < 2:
            sys.exit("用法：--find 关键词")
        kw = "".join(args[1:])
        hits = [(n, t) for n, t in items.items() if kw in t]
        if not hits:
            print(f"宋本398条中无「{kw}」。")
            print("提示：这里只收伤寒论宋本正文，不含金匮、不含讲稿解释。")
            return 1
        print(f"「{kw}」命中 {len(hits)} 条：")
        for n, t in hits:
            print(f"\n[宋本{n}] {t}")
        return 0

    ok = True
    for a in args:
        a = re.sub(r"^条文", "", a.strip())
        n = cn_to_int(a)
        if n is None:
            print(f"无法识别：{a}")
            ok = False
            continue
        ok = show(items, n) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
