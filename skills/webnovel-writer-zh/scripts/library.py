"""Local Chinese fiction index. Only the caller supplies semantic annotations."""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

NUM = r"[零〇一二两三四五六七八九十百千万廿\d]+"
TITLE = re.compile(rf"(?m)^[ \t　]*(?:#{{1,6}}[ \t]*)?(?:(?:第{NUM}卷[ \t　]*)?第[ \t　]*{NUM}[ \t　]*(?:章|[节回幕篇](?=[ \t　：:.、]|$))|收官章{NUM}|(?:序章|楔子|尾声|后记|番外|终章|最终章)(?![，。])|Chapter[ \t]+\d+)[^\n]{{0,64}}$", re.I)
FIELDS = ("event", "style", "pace", "hook", "payoff")


def decode(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("无法解码，请先转为 UTF-8")


def sections(text):
    start, title = 0, '卷首或未分章'
    for match in TITLE.finditer(text):
        body = text[start:match.start()].strip()
        if body:
            yield title, body
        start, title = match.end(), match.group().strip()
    if text[start:].strip():
        yield title, text[start:].strip()


def split_body(body, size=6000):
    start = 0
    while len(body) - start > size:
        end = body.rfind('\n', start + size // 2, start + size)
        if end < 0:
            end = start + size - 1
        yield body[start:end+1]
        start = end + 1
    yield body[start:]


def counts(body):
    compact = ''.join(body.split())
    sentences = [s for s in re.split(r'[。！？!?…]+[”」』"]*', compact) if s]
    return Counter(chars=len(compact), paragraphs=sum(bool(x.strip()) for x in body.splitlines()),
                   sentences=len(sentences), short=sum(len(x) <= 12 for x in sentences),
                   quoted=sum(len(m[1]) for m in re.finditer(r'[“「『"]([^”」』"]*)[”」』"]', compact)),
                   **Counter(c for c in compact if c in '，。！？、：；…—'))


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS books(id TEXT PRIMARY KEY, name TEXT, stats TEXT);
    CREATE TABLE IF NOT EXISTS parts(book TEXT, n INTEGER, chapter INTEGER, title TEXT,
        part INTEGER, total INTEGER, body TEXT, note TEXT, PRIMARY KEY(book,n));
    CREATE INDEX IF NOT EXISTS todo ON parts(book,n) WHERE note IS NULL;
    """)
    return db


def ingest(db, path):
    data = path.read_bytes()
    key = hashlib.sha256(data).hexdigest()[:16]
    if db.execute('SELECT 1 FROM books WHERE id=?', (key,)).fetchone():
        return key
    text = decode(data).replace('\r\n','\n').replace('\r','\n')
    stats, n = Counter(), 0
    with db:
        for ch, (title, body) in enumerate(sections(text), 1):
            stats.update(counts(body))
            pieces = list(split_body(body))
            for i, piece in enumerate(pieces, 1):
                n += 1
                db.execute('INSERT INTO parts VALUES(?,?,?,?,?,?,?,NULL)',
                           (key,n,ch,title,i,len(pieces),piece))
        if not n:
            raise ValueError(f'{path.name} 没有可读正文')
        db.execute('INSERT INTO books VALUES(?,?,?)', (key,path.name,json.dumps(stats)))
    return key


def status(db):
    for row in db.execute("""SELECT id,name,stats,max(chapter) chapters,count(*) parts,
        count(note) reviewed,max(total) longest FROM books JOIN parts ON id=book GROUP BY id"""):
        item = dict(row)
        item['stats'] = json.loads(item['stats'])
        if item['longest'] > 6 or item['chapters'] == 1:
            item['warning'] = '请核对标题格式和分章'
        yield item


def batch(db, book, mode, limit, start):
    if not db.execute('SELECT 1 FROM books WHERE id=?',(book,)).fetchone():
        raise ValueError('未知书号')
    if mode == 'notes':
        rows = db.execute("SELECT note FROM parts WHERE book=? AND n>=? AND note IS NOT NULL ORDER BY n LIMIT ?",(book,start,limit))
        return [json.loads(r[0]) for r in rows]
    condition = {'next':'AND note IS NULL', 'read':'', 'edges':'AND part=total'}[mode]
    rows = db.execute(f"SELECT * FROM parts WHERE book=? AND n>=? {condition} ORDER BY n LIMIT ?",(book,start,limit))
    out = []
    for row in rows:
        d = dict(row)
        d.pop('note')
        if mode == 'edges':
            d['end'] = d.pop('body')[-350:]
            after = db.execute("SELECT substr(body,1,350) FROM parts WHERE book=? AND n=?",(book,row['n']+1)).fetchone()
            d['next_open'] = after[0] if after else None
        out.append(d)
    return out


def save(db, items):
    if not isinstance(items,list) or not items:
        raise ValueError('需要非空 JSON 数组')
    with db:
        for item in items:
            if (not isinstance(item,dict) or set(item) != {'book','n',*FIELDS}
                    or type(item['n']) is not int or not isinstance(item['book'],str)
                    or any(not isinstance(item[k],str) or not item[k].strip() for k in FIELDS)):
                raise ValueError('请核对笔记字段')
            result = db.execute("UPDATE parts SET note=? WHERE book=? AND n=? AND note IS NULL",
                                (json.dumps(item,ensure_ascii=False),item['book'],item['n']))
            if result.rowcount != 1:
                raise ValueError('笔记重复或编号不存在，整批取消')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',default='novels.sqlite3')
    sub = parser.add_subparsers(dest='action',required=True)
    sub.add_parser('index').add_argument('source',type=Path)
    sub.add_parser('status')
    sub.add_parser('save').add_argument('file',type=Path)
    for name in ('read','edges','next','notes'):
        cmd = sub.add_parser(name)
        cmd.add_argument('book')
        cmd.add_argument('--start',type=int,default=1)
        cmd.add_argument('--limit',type=int,default=2 if name in ('next','read') else 10)
    a = parser.parse_args()
    db = connect(a.db)
    if a.action == 'index':
        paths = [a.source] if a.source.is_file() else sorted(a.source.rglob('*'))
        files = [p for p in paths if p.is_file() and p.suffix.lower() in ('.txt','.md')]
        if not files:
            parser.error('未找到 TXT 或 Markdown 文件')
        for p in files:
            ingest(db,p)
    elif a.action == 'save':
        save(db,json.loads(a.file.read_text(encoding='utf-8-sig')))
    elif a.action != 'status':
        if not 1 <= a.limit <= 100 or a.start < 1:
            parser.error('start >= 1, limit 1–100')
        print(json.dumps(batch(db,a.book,a.action,a.limit,a.start),ensure_ascii=False,indent=2))
        return
    print(json.dumps(list(status(db)),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
