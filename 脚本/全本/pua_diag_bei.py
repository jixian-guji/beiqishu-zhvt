# -*- coding: utf-8 -*-
"""北齐书 PUA 逐码诊断：出现次数、上下文、魏书表默认定字。"""
import collections
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pua_map_wei import map_pua  # noqa: E402

S = open(os.path.join(HERE, "北齐书_底本.txt"), encoding="utf-8").read()
body = re.sub(r"^校勘记\n.*?(?=^\s*第[一二三四五六七八九十百〇零]+卷|\Z)",
              "", S, flags=re.S | re.M)
cnt = collections.Counter(c for c in body if 0xE000 <= ord(c) <= 0xF8FF)
print("PUA %d 种 %d 处" % (len(cnt), sum(cnt.values())))
for c, n in cnt.most_common():
    i = body.find(c)
    ctx = body[max(0, i - 28):i + 29].replace("\n", "")
    out = map_pua(ctx)
    # 找出替换结果中对应位置（取上下文中间的 1-2 字）
    print("%s %2d  %s  =>  %s" % (hex(ord(c)), n, ctx, out))
