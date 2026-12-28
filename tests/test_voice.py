import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/webnovel-writer-zh/scripts'))
import voice
import library


class Voice(unittest.TestCase):
    def test_split(self):
        m = voice.measure('# 标题\n“却”\n门开了，他抬头，看见灯。')
        self.assertEqual(m['却'],0)
        self.assertEqual(m['独立对白段率'],50)
        self.assertEqual(m['多逗号句率'],100)

    def test_single(self):
        self.assertEqual(voice.profile([{'a':1}],{'a':2})['a']['position'],'高')
        with self.assertRaises(ValueError):
            voice.profile([])

    def test_join(self):
        db = library.connect(':memory:')
        self.addCleanup(db.close)
        for n in [1,2]:
            db.execute("INSERT INTO parts VALUES('k',?,1,'第一章',?,2,?,NULL)",(n,n,str(n)))
        self.assertEqual(list(voice.chapters(db,'k')),[(1,'第一章','12')])

    def test_empty(self):
        self.assertEqual(voice.measure('# 标题\n……'),{})
        self.assertEqual(voice.measure('“啊！”')['旁白段长中位'],0)
