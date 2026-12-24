# คลังคำสั่ง Prompt (Sites Worker ESM)

หน้าเว็บ static ไฟล์เดียว: ค้นหา กรองตามหมวด และกดคัดลอกคำสั่ง (มีตัวเลือกแนบ "กติกากลาง")
แก้เนื้อหาที่ `worker/index.js` (ตัวแปร `RULES`, `CATS`, `CMDS`) ไม่ต้องติดตั้ง dependency

```bash
cd prompt-commands
npm run build      # สร้าง dist/ จาก worker/index.js + .openai/hosting.json
npm run validate   # เช็กว่า dist ใช้งานได้ (GET / = 200, path อื่น = 404)
```

commands สำหรับ publish: `["bash","scripts/build.sh"]` และ `["node","scripts/validate-artifact.mjs"]`

หมายเหตุ: ไม่มีไฟล์ asset แยก ถ้าต้องใช้รูป ให้ฝัง data URL ใน `worker/index.js`
