# -*- coding: utf-8 -*-
"""《北齐书》底本诊断：结构、校勘记、异常字符。"""
import collections
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
S = open(os.path.join(HERE, "北齐书_底本.txt"), encoding="utf-8").read()
LINES = S.split("\n")
HAN = re.compile(r"[\u4e00-\u9fff]")
VOL_RE = re.compile(r"^\s*第[一二三四五六七八九十百〇零]+卷[　 ]+(.+?)\s*$")

vols = [(i, VOL_RE.match(l).group(1)) for i, l in enumerate(LINES) if VOL_RE.match(l)]
cjs = [i for i, l in enumerate(LINES) if l.strip() == "校勘记"]

print("=== 规模 ===")
print("字符 %d ｜ 行 %d ｜ 汉字 %d" % (len(S), len(LINES), len(HAN.findall(S))))
print("卷数 %d ｜ 首卷 %s ｜ 末卷 %s" % (len(vols), vols[0][1], vols[-1][1]))
print("校勘记 %d 处，所在卷:" % len(cjs))
for k, (i, title) in enumerate(vols):
    nxt = vols[k + 1][0] if k + 1 < len(vols) else len(LINES)
    cin = [j for j in cjs if i < j < nxt]
    if cin:
        print("  %s  校勘记行 %s" % (title, cin))

print("\n=== 目录（开头 50 条） ===")
head = S[:S.find("第一卷")]
for i, l in enumerate([x for x in head.split("\n") if x.strip()]):
    if i > 2:
        print("  " + l.strip())

print("\n=== 正文汉字 / 校勘记汉字 ===")
body = re.sub(r"^校勘记\n.*?(?=^\s*第[一二三四五六七八九十百〇零]+卷|\Z)",
              "", S, flags=re.S | re.M)
note = S[len(S) - len(body):] if False else ""
print("剥校勘记后汉字 %d" % len(HAN.findall(body)))

print("\n=== 异常字符 ===")
pua = collections.Counter(c for c in S if 0xE000 <= ord(c) <= 0xF8FF)
print("PUA %d 种 %d 处" % (len(pua), sum(pua.values())))
print("  " + " ".join("%s:%d" % (hex(ord(c)), n) for c, n in pua.most_common()))
ext = collections.Counter(c for c in S if 0x3400 <= ord(c) <= 0x4DBF or 0x20000 <= ord(c) <= 0x2FA1F)
print("扩展区 %d 种 %d 处" % (len(ext), sum(ext.values())))
for ch in "□■？?！\ufffd":
    print("  %s %d" % (repr(ch), S.count(ch)))
lat = collections.Counter(c for c in S if 0xFF21 <= ord(c) <= 0xFF3A or 0xFF41 <= ord(c) <= 0xFF5A)
print("  全角拉丁 " + " ".join("%s:%d" % (c, n) for c, n in lat.most_common()))

print("\n=== 正文中 ？ 非句末位置（疑似缺字） ===")
bad = []
for m in re.finditer("？", body):
    nxt = body[m.end():m.end() + 1]
    if nxt and HAN.match(nxt):
        bad.append((body[:m.start()].count("\n") + 1,
                    body[max(0, m.start() - 24):m.end() + 12].replace("\n", "")))
print("疑似 %d 处" % len(bad))
for ln, ctx in bad[:60]:
    print("  行%d %s" % (ln, ctx))

print("\n=== 方括号标记（正文） ===")
br = collections.Counter(re.findall(r"\[[^\[\]]{1,6}\]", body))
print("  " + " ".join("%s:%d" % (k, v) for k, v in br.most_common(20)))
