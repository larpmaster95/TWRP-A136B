import gzip, struct, unittest
from pathlib import Path
from image import parse, stock_check, transplant, sha_id, LIMIT, MARK, raw_ramdisk
STOCK=Path(__file__).resolve().parents[1]/'stock/recovery.img'
class ImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.b=STOCK.read_bytes()
    def test_stock(self):
        v,p,h,s,t=stock_check(self.b)
        self.assertEqual((v,p,len(self.b)),(2,2048,LIMIT))
        self.assertEqual(h[576:608],sha_id(s,v))
    def test_roundtrip(self):
        # Test the image mechanics against stock; no TWRP binary is claimed.
        out=transplant(self.b,self.b,check_twrp=False)
        v,p,h,s,t=parse(out); _,_,old,parts,_=parse(self.b)
        for k in ('kernel','dtb','dtbo','second'): self.assertEqual(s[k],parts[k])
        self.assertEqual(raw_ramdisk(s['ramdisk']),raw_ramdisk(parts['ramdisk']))
        self.assertEqual(h[44:48],old[44:48]); self.assertEqual(t,MARK)
        self.assertLessEqual(len(out),LIMIT)
    def test_reject_stock_as_twrp(self):
        with self.assertRaises(ValueError): transplant(self.b,self.b)
    def test_reject_truncated(self):
        with self.assertRaises(ValueError): parse(self.b[:100000])
    def test_bad_dtbo_offset(self):
        b=bytearray(self.b); struct.pack_into('<Q',b,1636,123)
        with self.assertRaises(ValueError): parse(b)
if __name__=='__main__': unittest.main()
