"""Read-only, chapter-level prose comparisons. No text is sent or saved."""
import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path
from statistics import median

QUOTE = re.compile(r'[“「『"]([^”」』"]*)[”」』"]')
TERMS = '似乎 仿佛 显然 竟然 有些 只是 但是 却 便 顿时 缓缓 下意识 不由得 片刻 突然 微微 原来 终于 于是 因为'.split()


def measure(body):
    lines = [re.sub(r'\s+', '', s) for s in body.splitlines()
             if s.strip() and not s.lstrip().startswith('#') and re.search(r'\w', s)]
    if not lines:
        return {}
    size = sum(map(len, lines))
    quoted = sum(len(m[1]) for s in lines for m in QUOTE.finditer(s))
    plain = [QUOTE.sub('', s) for s in lines]
    narrative = ''.join(plain)
    lens = [len(s) for s in plain if s]
    units = [s for line in plain for s in re.split('[。！？!?…]+', line) if s]
    def pct(n, total):
        return round(n * 100 / max(1, total), 2)
    info = {'段长中位': median(list(map(len, lines))),
            '短段率': pct(sum(len(x) <= 12 for x in lines),len(lines)),
            '引语占比': pct(quoted, size),
            '独立对白段率': pct(plain.count(''),len(lines)),
            '旁白段长中位': median(lens) if lens else 0,
            '多逗号句率': pct(sum(s.count('，') >= 2 for s in units),len(units))}
    for w in TERMS:
        info[w] = round(10000 * sum(s.count(w) for s in plain) / max(len(narrative),1), 2)
    return info


def chapters(db, book):
    buf = []
    for ch, n, title, part, total, body in db.execute(
            'SELECT chapter,n,title,part,total,body FROM parts WHERE book=? ORDER BY n',(book,)):
        if part == 1:
            start = n
        buf.append(body)
        if part == total:
            if title != '卷首或未分章' or ch != 1:
                yield start, title, ''.join(buf)
            buf.clear()


def profile(rows, draft=None):
    if not rows:
        raise ValueError('无可用章节，请检查书号、标题识别和范围')
    result = {}
    for key in rows[0]:
        vals = sorted(row[key] for row in rows)
        lo, hi = (vals[round((len(vals)-1)*p)] for p in (.1,.9))
        rec = dict(p10=lo, median=median(vals), p90=hi)
        if draft:
            v = draft[key]
            rec.update(draft=v, position='低' if v<lo else '高' if v>hi else '内')
        result[key] = rec
    return result


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('db',type=Path)
    p.add_argument('book')
    p.add_argument('--draft',type=Path)
    p.add_argument('--find',help='按字面查找含指定词的连续上下文')
    p.add_argument('--start',type=int,default=1,help='首片号下限')
    p.add_argument('--limit',type=int,default=3,help='最多显示多少条原文窗口')
    p.add_argument('--parts',type=int,nargs='+',help='限定章节首片号')
    a = p.parse_args()
    if not 1 <= a.limit <= 20:
        p.error('limit 1–20')
    db = sqlite3.connect(a.db.resolve().as_uri()+'?mode=ro', uri=True)
    rows = []
    for n,t,x in chapters(db,a.book):
        if n < a.start or (a.parts and n not in a.parts):
            continue
        if a.find:
            i = x.find(a.find)
            if i >= 0:
                rows.append(dict(n=n,title=t,offset=i,window=x[max(0,i-240):i+len(a.find)+240]))
                if len(rows)>=a.limit:
                    break
        elif (v:=measure(x)):
            rows.append(v)
    draft = measure(a.draft.read_text(encoding='utf-8-sig')) if a.draft else None
    if a.draft and not draft:
        p.error('空稿件')
    out = rows if a.find else {'chapters':len(rows),'metrics':profile(rows,draft)}
    print(json.dumps(out,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
