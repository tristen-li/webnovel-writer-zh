import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/webnovel-writer-zh/scripts'))
import library as lib


class Library(unittest.TestCase):
    def test_boundaries(self):
        text = '第一章 灯\n第四节车厢还亮着。\n第一回合刚结束。\n收官章一 门\n乙\n最终章 雨\n丙'
        self.assertEqual([x[0] for x in lib.sections(text)],['第一章 灯','收官章一 门','最终章 雨'])

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'sample.txt'
        self.database = self.path.with_suffix('.sqlite3')
        self.db = lib.connect(self.database)

    def tearDown(self):
        self.db.close()

    def load(self, text, enc='utf8'):
        self.path.write_bytes(text.encode(enc))
        return lib.ingest(self.db,self.path)

    def test_edges(self):
        b = self.load('第一章 小店\r\n“少了一件。”\r\n第2章 门口\r\n谁领走的？','gb18030')
        edges = lib.batch(self.db,b,'edges',5,1)
        self.assertEqual(edges[0]['next_open'],'谁领走的？')
        self.assertIsNone(edges[-1]['next_open'])
        self.assertEqual(next(lib.status(self.db))['stats']['quoted'],5)

    def test_long(self):
        body = '猫'*6100 + '\n' + '桥'*6100
        b = self.load('## 第十二回\n'+body,'utf-16')
        rows = lib.batch(self.db,b,'next',10,1)
        self.assertEqual(''.join(x['body'] for x in rows),body)
        self.assertEqual(len(lib.batch(self.db,b,'edges',10,1)),1)
        self.assertLessEqual(max(len(x['body']) for x in rows),6000)

    def test_resume(self):
        b = self.load('第1章\n甲\n第2章\n乙')
        note = dict.fromkeys(lib.FIELDS,'未见')
        note.update(book=b,n=1)
        with self.assertRaises(ValueError):
            lib.save(self.db,[note,note])
        self.assertEqual(next(lib.status(self.db))['reviewed'],0)
        lib.save(self.db,[note])
        self.db.close()
        self.db = lib.connect(self.database)
        self.assertEqual(lib.batch(self.db,b,'next',1,1)[0]['n'],2)
        self.assertEqual(lib.batch(self.db,b,'notes',1,1),[note])

    def test_versions(self):
        b = self.load('旧稿')
        self.assertEqual(b,self.load('旧稿'))
        self.assertNotEqual(b,self.load('新稿'))
        self.assertEqual(len(list(lib.status(self.db))),2)

    def test_empty(self):
        with self.assertRaises(ValueError):
            self.load('  \n')
        self.assertEqual(list(lib.status(self.db)),[])


if __name__ == '__main__':
    unittest.main()
