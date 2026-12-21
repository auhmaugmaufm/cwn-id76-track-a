#!/usr/bin/env python3
"""สร้างภาพทดสอบ BloodCount (TEST-DATA.md) · ใช้: python3 fixtures/make_fixtures.py [outdir]

  <outdir>/real/<ชื่อ>  = JPG จริง 640x480
  <outdir>/fake/<ชื่อ>  = ชื่อเดียวกัน เนื้อเป็นไบต์สุ่ม (ไม่ใช่ภาพ) · ผลในเว็บต้องเหมือนกัน
mock ตัดสินผลจากชื่อไฟล์เท่านั้น จึงไม่ต้องวาดเซลล์ตามชื่อ (วาดวงกลมประกอบพอเป็นภาพ)
"""
import io, os, random, sys
from PIL import Image, ImageDraw

W, H = 640, 480
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else HERE

# (ชื่อไฟล์) ตาราง 2 ของ TEST-DATA.md
RULE_NAMES = [
    "r11_w1_p1", "r11_w2_p1", "r11_w3_p1", "r11_w4_p1",
    "r11_w1_p3", "r11_w1_p4", "r11_w1_p5",
    "r4_w1_p1", "r5_w1_p1", "r6_w1_p1", "r7_w1_p1", "r8_w1_p1", "r9_w1_p1",
    "r0_w0_p0", "r0_w1_p0", "r37_w1_p1", "r38_w1_p1", "r39_w1_p1", "r0_w1_p1",
    "r39_w3_p0", "r6_w3_p1", "r11_w3_p4",
    "slide",
    "r11_w1_p1_fail2", "r11_w1_p1_poison",
]
SIZE_EXACT, SIZE_OVER = 5242880, 5242881


def parse(name):
    import re
    m = re.match(r"^r(\d+)_w(\d+)_p(\d+)", name)
    return tuple(int(x) for x in m.groups()) if m else (12, 1, 1)


def real_jpg(name, pad_to=None):
    rbc, wbc, plt = parse(name)
    rnd = random.Random(name)
    im = Image.new("RGB", (W, H), (245, 225, 230))
    d = ImageDraw.Draw(im)
    def blob(n, r, fill):
        for _ in range(min(n, 60)):
            x, y = rnd.randint(r, W - r), rnd.randint(r, H - r)
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
    blob(rbc, 28, (200, 60, 70)); blob(wbc, 40, (90, 60, 160)); blob(plt, 8, (150, 120, 190))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=85)
    data = buf.getvalue()
    if pad_to:  # เติมไบต์หลัง EOI ให้ได้ขนาดพอดี (ภาพยังเปิดได้)
        data += b"\0" * (pad_to - len(data))
    return data


def fake(name, size=4096):
    return random.Random("fake:" + name).randbytes(size)


def write(sub, fname, data):
    p = os.path.join(OUT, sub); os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, fname), "wb") as f:
        f.write(data)


def main():
    for n in RULE_NAMES:
        write("real", n + ".jpg", real_jpg(n))
        write("fake", n + ".jpg", fake(n))
    for size in (SIZE_EXACT, SIZE_OVER):
        n = f"size_{size}"
        write("real", n + ".jpg", real_jpg(n, pad_to=size))
        write("fake", n + ".jpg", fake(n, size))
    # ชนิดที่ต้องปฏิเสธ (G2)
    write("real", "note.txt", b"not an image\n")
    gif = io.BytesIO(); Image.new("RGB", (64, 48), "white").save(gif, "GIF")
    write("real", "anim.gif", gif.getvalue())
    write("fake", "note.txt", b"not an image\n")
    write("fake", "anim.gif", fake("anim.gif", 512))
    print("fixtures ->", OUT)


if __name__ == "__main__":
    main()
