# ฝุ่น PM2.5 ประเทศไทย บน Grafana

[![ci](https://github.com/nuttakulsv/pm25-thailand/actions/workflows/ci.yml/badge.svg)](https://github.com/nuttakulsv/pm25-thailand/actions/workflows/ci.yml)
[English](README.en.md)

แดชบอร์ดฝุ่นจากสถานีของกรมควบคุมมลพิษกว่า 180 แห่ง เก็บย้อนหลังลงฐานข้อมูลของคุณเอง และแจ้งเตือนเข้า LINE ได้ ทำด้วย InfluxDB, Telegraf และ Grafana รันบนเครื่องตัวเองได้ในสองคำสั่ง ไม่ต้องสมัคร API key

![แดชบอร์ด PM2.5 มีแผนที่รายสถานี ตารางเรียงจากมากไปน้อย และกราฟรายชั่วโมงของเชียงใหม่](docs/dashboard.webp)

## เริ่มใช้

ต้องมี Docker กับ Compose

```sh
git clone https://github.com/nuttakulsv/pm25-thailand && cd pm25-thailand
./setup.sh
docker compose up -d
```

เปิด <http://localhost:3000> ได้เลย ไม่ต้องล็อกอิน แผนที่ขึ้นในไม่กี่วินาที ส่วนกราฟย้อนหลัง 7 วันใช้เวลาราวหนึ่งถึงสองนาที

อยากแก้แดชบอร์ด ให้ล็อกอินเป็น `admin` รหัสผ่านอยู่ใน `.env` บรรทัด `ADMIN_PASSWORD`

## แจ้งเตือนเข้า LINE

LINE Notify ปิดไปแล้วตั้งแต่ 31 มีนาคม 2568 ชุดนี้ใช้ LINE Messaging API ผ่าน [alertmanager-line](https://github.com/nuttakulsv/alertmanager-line) ซึ่งมีวิธีขอ token และหา ID ของกลุ่ม ใส่สองค่านี้ใน `.env`

```sh
LINE_CHANNEL_ACCESS_TOKEN=...
LINE_TO=C...
```

แล้วรัน `docker compose --profile line up -d`

ค่าเริ่มต้นจะเตือนเมื่อค่าเฉลี่ยของจังหวัดเกิน 75 µg/m³ (ระดับสีแดง) และเมื่อไม่ได้รับข้อมูลใหม่เกิน 3 ชั่วโมง ทุกจังหวัดรวมอยู่ในข้อความเดียว เพื่อประหยัดโควตาฟรีของ LINE แก้เกณฑ์ได้ใน `grafana/provisioning/alerting/pm25.yml`

## ข้างในทำงานยังไง

```mermaid
flowchart LR
  A[Air4Thai] -->|ทุก 10 นาที| T[Telegraf] --> I[(InfluxDB)]
  A -->|ย้อนหลังรายชั่วโมง| H[history.py] --> I
  I --> G[Grafana] -.-> L[alertmanager-line] -.-> LINE
```

| measurement | มาจาก | ค่า |
|---|---|---|
| `air` | ค่าล่าสุดของทุกสถานี | `pm25` `pm10` `o3` `co` `no2` `so2` `aqi` `lat` `lon` |
| `air_1h` | ค่ารายชั่วโมงย้อนหลัง | `pm25_1h` `pm10_1h` |

เขียน query เองได้ด้วย InfluxQL เช่น ค่าเฉลี่ยรายวันของเชียงใหม่

```sql
SELECT mean("pm25_1h") FROM "air_1h"
WHERE "province" = 'เชียงใหม่' AND time > now() - 30d
GROUP BY time(1d) tz('Asia/Bangkok')
```

## เรื่องที่ควรรู้ก่อนอ่านตัวเลข

- `pm25` เป็น**ค่าเฉลี่ย 24 ชั่วโมง** ใช้เทียบมาตรฐานไทย 37.5 µg/m³ ได้ ส่วน `pm25_1h` เป็นค่ารายชั่วโมง แกว่งกว่ามาก จึงแยกเก็บคนละที่
- สถานีที่เงียบเกิน 3 ชั่วโมงจะหายจากแผนที่ ดีกว่าโชว์ค่าเก่าเหมือนเป็นค่าปัจจุบัน
- หลายสถานีไม่มีข้อมูลย้อนหลังรายชั่วโมง โดยเฉพาะในกรุงเทพฯ ตอนทดสอบเมื่อธันวาคม 2569 มีข้อมูลย้อนหลัง 112 จาก 181 สถานี
- เซิร์ฟเวอร์ Air4Thai ส่งใบรับรอง TLS มาไม่ครบ โปรแกรมบน Linux จึงต่อไม่ได้ ชุดนี้แนบใบรับรองกลางของ Let's Encrypt ไว้ใน `certs/` แทนการปิดการตรวจสอบ
- อย่าใช้ตัวเลขนี้แทนประกาศทางการเรื่องสุขภาพ

## เปิดให้คนอื่นดู

Grafana เปิดไว้แค่ในเครื่องตัวเอง ถ้าจะเปิดสู่อินเทอร์เน็ตให้วาง reverse proxy ที่มี HTTPS ไว้ข้างหน้า ผู้ชมส่ง query อ่านข้อมูลฝุ่นได้ทุกอย่าง แต่บัญชีที่ Grafana ใช้แก้หรือลบไม่ได้ ข้อนี้มีเทสต์คุมอยู่

## ทดสอบ

```sh
python3 test/check.py
```

เทสต์จะถาม Grafana ทีละช่องว่ามีข้อมูลจริง และกฎแจ้งเตือนทำงานได้ CI รันชุดเต็มกับข้อมูลจริงทุกสัปดาห์ ถ้า Air4Thai เปลี่ยนรูปแบบจะรู้ก่อน

## ที่เกี่ยวข้อง

- [alertmanager-line](https://github.com/nuttakulsv/alertmanager-line) ส่งแจ้งเตือนจาก Prometheus และ Grafana เข้า LINE
- [prometheus-grafana-stack](https://github.com/nuttakulsv/prometheus-grafana-stack) ชุดดูแลระบบครบ metrics, logs, traces
- [thailand-map](https://github.com/nuttakulsv/thailand-map) แผนที่ประเทศไทยสำหรับเว็บ

ข้อมูลเป็นของ[กรมควบคุมมลพิษ](http://air4thai.pcd.go.th) โครงการนี้ไม่ได้เกี่ยวข้องกับกรมฯ โค้ดใช้สัญญาอนุญาต MIT
