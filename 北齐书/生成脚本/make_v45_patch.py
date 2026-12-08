# -*- coding: utf-8 -*-
"""生成《北齐书》卷45（颜之推传）乱码段校补补丁 v45_patch.json。

办法：底本卷45 与维基文库校本（中华书局 1972 年本同源）整体对齐，
      对齐率 < 0.70 的段整段取校本；>= 0.70 的段只替换含乱码字符的块。
底本原貌留档，补丁仅作用于解析产物。
"""
import collections
import difflib
import json

V = json.load(open("vols.json", encoding="utf-8"))
X = next(y for y in V if y["no"] == 45)
A = X["paras"]
B = [p for p in json.load(open("_v45_s.json", encoding="utf-8"))[4:]
     if not p.startswith("==")]

OK = set("，。、；：？！“”‘’（）《》【】…—·　〇○◎□■「」『』\"'() \u3000")


def good(ch):
    o = ord(ch)
    return (0x4e00 <= o <= 0x9fff or 0x3400 <= o <= 0x4dbf
            or 0x20000 <= o <= 0x2fa1f or ch in OK)


def bad(s):
    return any(not good(c) for c in s) or "?" in s


def flat(ps):
    s, idx = "", []
    for k, p in enumerate(ps):
        idx += [k] * len(p)
        s += p
        idx.append(-1)
        s += "\n"
    return s, idx


sa, ia = flat(A)
sb, ib = flat(B)
sm = difflib.SequenceMatcher(None, sa, sb, autojunk=False)
ops = sm.get_opcodes()


def para_of(ai):
    if ai < len(ia) and ia[ai] >= 0:
        return ia[ai]
    if ai > 0 and ia[ai - 1] >= 0:
        return ia[ai - 1]
    return -1


base, acc = {}, 0
for k, p in enumerate(A):
    base[k] = acc
    acc += len(p) + 1

mp = collections.defaultdict(collections.Counter)
span = {}
for op, a0, a1, b0, b1 in ops:
    if op == "equal":
        for k, j in zip(ia[a0:a1], ib[b0:b1]):
            if k >= 0 and j >= 0:
                mp[k][j] += 1
    for ak in {para_of(a0), para_of(max(a0, a1 - 1))}:
        if ak < 0:
            continue
        lo, hi = span.get(ak, (10 ** 9, -1))
        span[ak] = (min(lo, b0), max(hi, b1))

ratio = {k: sum(mp[k].values()) / max(1, len(A[k])) for k in range(len(A))}

patch = {}
for k, p in enumerate(A):
    if not bad(p):
        continue
    if ratio[k] < 0.70:
        lo, hi = span[k]
        rep = "".join(sb[lo:hi]).replace("\n", "")
        patch[k] = rep
        print("段%-2d r%.2f 整段替换 校[%d:%d] %d→%d字"
              % (k, ratio[k], lo, hi, len(p), len(rep)))
        continue
    segs = []
    for op, a0, a1, b0, b1 in ops:
        if op == "equal" or para_of(a0) != k:
            continue
        seg = sa[a0:a1]
        if not bad(seg):
            continue
        segs.append((a0 - base[k], a1 - base[k], "".join(sb[b0:b1])))
    if not segs:
        print("段%-2d r%.2f 仍无块（需单独处理）" % (k, ratio[k]))
        continue
    new = p
    for s0, s1, rep in reversed(segs):
        if 0 <= s0 <= s1 <= len(new):
            new = new[:s0] + rep + new[s1:]
    patch[k] = new
    print("段%-2d r%.2f 块替换%d %d→%d" % (k, ratio[k], len(segs), len(p), len(new)))

json.dump({str(k): t for k, t in patch.items()},
          open("v45_patch.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("补丁段", sorted(patch))

# ---- 手工兜底：段16/17 的损坏横跨段界，按校本对句补足 ----
A16 = A[16]
if A16.endswith("萧?"):
    A16 = A16[:-2] + "萧、张辅沛，姓在河书。今日公卿，抑亦天授，与之为治，何欲不从。"
A16 = A16.replace("选□举能", "选众举能")
patch[16] = A16
A17 = A[17]
patch[17] = A17[A17.index("未必稽首天师"):]
print("段16/17 手工兜底：%d / %d 字" % (len(patch[16]), len(patch[17])))

json.dump({str(k): t for k, t in patch.items()},
          open("v45_patch.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

# ---- 补丁后审计 ----
NEW = [patch.get(k, p) for k, p in enumerate(A)]
print("\n=== 补丁后审计 ===")
for k, p in enumerate(NEW):
    if bad(p):
        b = [c for c in p if not good(c)]
        print("段%-2d 仍含异常 %s ... %r" % (k, sorted(set(b))[:6],
              "".join("□" if not good(c) else c for c in p)[:0] or ""))
        for i, c in enumerate(p):
            if not good(c):
                print("     %r" % p[max(0, i - 18):i + 18])
tot = sum(len("".join(NEW)) for _ in [0])
print("卷45 校补后 %d 字（原 %d）" % (len("".join(NEW)), len("".join(A))))

# ---- 第二轮手工兜底：段界处脱字，按校本对句补足 ----
fix18 = patch.get("18") or A[18]
if fix18.endswith("，?"):
    patch[18] = fix18[:-1]                     # 「过荷恩私，」后接段19「三折寒胶…」
fix32 = patch.get("32") or A[32]
if fix32.endswith("舟师次乎?"):
    patch[32] = fix32[:-1] + "武昌，抚军镇于夏汭。"   # 校本卷45 同句
p33 = patch.get("33") or A[33]
p33 = "（" + p33[p33.index("时遣徐州刺史"):]
p33 = p33.replace("指余棹?", "指余櫂")
patch[33] = p33
p34 = patch.get("34") or A[34]
if p34.startswith("櫂于两东"):
    patch[34] = p34[1:]                        # 「櫂」已随段33 末字补入
p35 = patch.get("35") or A[35]
if p35.endswith("陆?"):
    patch[35] = p35[:-1]                       # 段36 起「氏为之…」
json.dump({str(k): t for k, t in patch.items()},
          open("v45_patch.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

NEW = [patch.get(k, p) for k, p in enumerate(A)]
print("\n=== 第二轮审计 ===")
left = 0
for k, p in enumerate(NEW):
    for i, c in enumerate(p):
        if not good(c):
            left += 1
            print("段%-2d %r" % (k, p[max(0, i - 16):i + 16]))
print("残留异常 %d 处｜卷45 共 %d 字" % (left, len("".join(NEW))))
