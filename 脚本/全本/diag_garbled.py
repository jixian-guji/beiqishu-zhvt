# -*- coding: utf-8 -*-
"""扫描北齐书底本中 GBK 字节错映射造成的整段乱码。"""
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
S = open(os.path.join(HERE, "北齐书_底本.txt"), encoding="utf-8").read()
body = re.sub(r"^※?校勘记\n.*?(?=^\s*第[一二三四五六七八九十百〇零]+卷|\Z)",
              "", S, flags=re.S | re.M)


def odd(c):
    o = ord(c)
    if 0x4E00 <= o <= 0x9FFF:
        return False
    if 0x3000 <= o <= 0x303F:       # CJK 标点、全角空格
        return False
    if 0xFF00 <= o <= 0xFFEF:       # 全角字符（含拉丁、标点）
        return False
    if c in "\n\r\t ":
        return False
    if c in "「」『』（）、。，；：！？·—…□《》[]":
        return False
    return True


blocks = []
cur = []
for i, line in enumerate(body.split("\n")):
    n = sum(odd(c) for c in line)
    if n >= 4 and n / max(1, len(line)) > 0.06:
        cur.append((i, n, line))
    else:
        if cur:
            blocks.append(cur)
            cur = []
if cur:
    blocks.append(cur)

print("乱码行段 %d 处" % len(blocks))
for b in blocks:
    print("=" * 70)
    print("行 %d-%d ｜ 异常字符 %d ｜ 首行:" % (b[0][0], b[-1][0], sum(x[1] for x in b)))
    print(b[0][2][:300])
    print("末行:", b[-1][2][:160])
