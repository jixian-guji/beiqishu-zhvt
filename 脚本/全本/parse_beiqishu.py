# -*- coding: utf-8 -*-
r"""《北齐书》底本解析器（唐·李百药，50 卷）

底本结构：
  卷首「北齐书」＋50 条目录（3 条连写，不作准据）
  正文卷题 50 条：《第N卷　　{补}帝纪/列传第N[一]》
  每卷首行 = 该卷人物名单（作 short），其后 1,000 字硬切段为正文
  卷末 20 卷带「校勘记」或「※校勘记」，整段剥除
  正文、卷题中 [一]～[一九] 为校勘编号，剥除
"""
import json
import os
import re

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
SRC = "北齐书_底本.txt"

VOL_RE = re.compile(r"^\s*第([一二三四五六七八九十百〇零]+)卷[　 ]+(.+?)\s*$")
NOTE_RE = re.compile(r"^※?校勘记\s*$")
MARK_RE = re.compile(r"\[[一二三四五六七八九十○]{1,3}\]")
NAME_SPLIT = re.compile(r"[　 ]+")
# 底本按 1,000 字硬切段，论赞常嵌在段中；此处切出独立段供黑体标目
LUN_AT = re.compile(r"(?:^|(?<=[。！？」]))(?=史臣曰|论曰|赞曰)")

CN = "〇一二三四五六七八九"


def cn2num(s):
    """中文数字转阿拉伯（卷次）。"""
    if s == "十":
        return 10
    if "十" in s:
        a, b = s.split("十", 1)
        return (CN.index(a) if a else 1) * 10 + (CN.index(b) if b else 0)
    if s == "百":
        return 100
    if "百" in s:
        a, b = s.split("百", 1)
        return (CN.index(a) if a else 1) * 100 + (cn2num(b) if b else 0)
    return CN.index(s) if s in CN else int(s)


def num2cn(n):
    """阿拉伯数字转中文（书口卷次）。"""
    if n < 10:
        return CN[n]
    if n < 20:
        return "十" + (CN[n % 10] if n % 10 else "")
    if n < 100:
        return CN[n // 10] + "十" + (CN[n % 10] if n % 10 else "")
    return CN[n // 100] + "百" + (num2cn(n % 100) if n % 100 else "")


def parse():
    lines = open(SRC, encoding="utf-8").read().splitlines()

    # ① 卷题行（正文 50 条，唯一准据）
    marks = []
    for i, l in enumerate(lines):
        m = VOL_RE.match(l)
        if m:
            marks.append((i, cn2num(m.group(1)), MARK_RE.sub("", m.group(2)).strip()))
    assert len(marks) == 50, "卷题行数 %d ≠ 50" % len(marks)
    assert [x[1] for x in marks] == list(range(1, 51)), "卷次不连续"

    # ② 逐卷切分：卷末校勘记整段剥除
    vols = []
    for k, (li, no, title) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        seg = lines[li + 1:end]
        for j, l in enumerate(seg):
            if NOTE_RE.match(l.strip()):
                seg = seg[:j]
                break
        # 卷首人物名单（独立一行、无句读、长度 <= 120）
        raw = [l.strip() for l in seg if l.strip()]
        names = ""
        if raw:
            t = MARK_RE.sub("", raw[0]).strip()
            if len(t) <= 120 and not re.search(r"[，。、；：？！]", t):
                names = t
                raw = raw[1:]
        paras = []
        for l in raw:
            l = MARK_RE.sub("", l).strip()
            if not l:
                continue
            cuts = [m.start() for m in LUN_AT.finditer(l)]
            if not cuts:
                paras.append(l)
                continue
            last = 0
            for c in cuts + [len(l)]:
                seg = l[last:c].strip()
                if seg:
                    paras.append(seg)
                last = c
        # 卷45（颜之推传）底本编码损坏，按维基文库校本校补；补丁见 make_v45_patch.py
        if no == 45:
            import os as _os
            _pj = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                                "v45_patch.json")
            if _os.path.exists(_pj):
                _pt = json.load(open(_pj, encoding="utf-8"))
                n = 0
                for k, txt in _pt.items():
                    i = int(k)
                    if 0 <= i < len(paras) and paras[i] != txt:
                        paras[i] = txt
                        n += 1
                print("卷45 校补 %d 段" % n)
        short = NAME_SPLIT.split(names, 1)[0] if names else title
        if len(short) > 7:
            short = short[:7]
        vols.append({
            "no": no,
            "bu": title,
            "ord": title,
            "title": title,
            "head": title + "　" + names,
            "short": short,
            "juanstr": "卷" + num2cn(no),
            "paras": paras,
        })
    return vols


if __name__ == "__main__":
    vols = parse()
    H = re.compile(r"[\u4e00-\u9fff]")
    print("卷数", len(vols), "| 首卷", vols[0]["juanstr"], "| 末卷", vols[-1]["juanstr"])
    bad = [v for v in vols if not v["paras"]]
    print("正文为空", len(bad), [v["no"] for v in bad[:10]])
    han = sum(len(H.findall("".join(v["paras"]))) for v in vols)
    print("正文汉字", han)
    for no in (1, 17, 31, 45, 50):
        v = next(x for x in vols if x["no"] == no)
        print("  卷%-3d %-10s 篇题=%-14s 段数=%4d 汉字=%7d"
              % (no, v["juanstr"], v["short"], len(v["paras"]),
                 len(H.findall("".join(v["paras"])))))
    for lo, hi in [(1, 17), (18, 33), (34, 50)]:
        n = sum(len(H.findall("".join(v["paras"])))
                for v in vols if lo <= v["no"] <= hi)
        print("册卷%3d-%3d 汉字 %7d" % (lo, hi, n))
    print("最长篇题 top5",
          sorted([(len(v["short"]), v["no"], v["short"]) for v in vols],
                 reverse=True)[:5])
    json.dump(vols, open("vols.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("已写 vols.json")
