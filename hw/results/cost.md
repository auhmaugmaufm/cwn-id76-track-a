# ค่าใช้จ่าย Vast.ai · แทร็ก A

> สร้างด้วย `tools/make_p7_docs.py` จาก `results/vast_billing.csv` และ `results/cost-src/vast_instance_{start,end}.json`
> **หมายเหตุ:** ไม่มีไฟล์ Billing CSV จากหน้าเว็บ Vast (ผู้ใช้ไม่ได้ export) · `vast_billing.csv` สร้างจาก `vastai show invoices --raw` (API ของ Vast เอง 4 แถวของ instance นี้) ไม่ใช่ไฟล์ export จากหน้าเว็บ

| รายการ | ค่า |
|---|---|
| instance id | 67089493 |
| ป้าย | hw-76a-vul8gd |
| GPU | 2× RTX 3090 (China, CN) |
| $/ชม. (รวม disk) | 0.2968 |
| disk | 25 GB |
| เวลาเช่า (จาก end.json duration) | 1.980 ชม. (7127 วิ) |
| เริ่ม (UTC) | 2026-12-21 07:36:41 (ปลายสร้าง instance · ไทย 14:36:41) |
| จบ (destroy, UTC) | 2026-12-21 09:40:08 (ไทย 16:40:08 · จาก handoff + `instances_empty.txt`) |
| เครื่องที่เปิดไม่ขึ้น | ไม่มี (instance เดียว) |

## แถวใบแจ้งหนี้

| รายการ | จำนวน | อัตรา | USD |
|---|---:|---:|---:|
| Instance 67089493 GPU charge:  hours * $/hr | 2.081 | 0.2667 | 0.555 |
| Instance 67089493 storage charge: hours * $/hr | 2.095 | 0.0301 | 0.063 |
| Instance 67089493 download charge | 3.649 | 0.016 | 0.057 |
| Instance 67089493 upload charge | 0.300 | 0.017 | 0.005 |

**รวม 0.6800 USD** (= credit ที่ลดลง: total_spend จาก `vastai show user` 0.6801)

ตรวจไขว้ 1: ใบแจ้งหนี้รวม 0.6800 เทียบ credit ที่ลดลง (`vastai show user` total_spend 0.6801) ต่าง 0.01% (≤ 1%)

ตรวจไขว้ 2: `dph_total × duration` = 0.5875 USD ต่างจากใบแจ้งหนี้ 13.6% (> 1%) · สาเหตุที่เห็นในข้อมูล: ใบแจ้งหนี้คิดเวลา GPU 2.081 ชม. และ disk 2.095 ชม. มากกว่า `duration` 1.980 ชม. ใน end.json (ช่วงสร้าง/เตรียม instance ถูกคิดเงิน) และใบแจ้งหนี้รวมค่ารับส่งข้อมูล 0.062 ที่ dph_total ไม่รวม · ใช้ใบแจ้งหนี้เป็นค่าจริง

> credit ก่อนเช่า 3.000 · ระหว่างเช่าอ่านได้ 2.334 (ก่อนใบแจ้งหนี้ครบ) · หลังรวมใบแจ้งหนี้ 2.3199
