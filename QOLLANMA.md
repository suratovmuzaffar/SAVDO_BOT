# Savdo bot

- `/start USER USER NARX` - 1-qatnashchi sotuvchi, 2-qatnashchi oluvchi.
- `/start USER s USER o NARX` - rollarni aniq ko‘rsatish. `s` — sotuvchi, `o` — oluvchi.
- `/start USER o USER s NARX` - rollarni teskari tartibda ko‘rsatish.
- Narxni `100000` yoki `100.000` ko‘rinishida kiriting.
- `/status` - savdo holati va boshlangan sana/vaqt.
- `/end RAQAM` yoki qatnashchi xabariga reply qilib `/end` - savdoni yakunlaydi.
- `/cancel RAQAM` yoki qatnashchi xabariga reply qilib `/cancel` - savdoni bekor qiladi; faol savdoda vaqtinchalik adminliklarni ham olib tashlaydi.
- Chek yoki oluvchining xabariga reply qilib `/confirm`, yoxud `/confirm RAQAM` - to‘lovni tasdiqlab savdoni `SAVDODA` bosqichiga o‘tkazadi.

`.env`dagi `SERVICE_FEE_PERCENT=10` xizmat haqini 10% qilib belgilaydi. Savdo tasdiqlangach, to‘lov xabarida narx, xizmat haqi va jami summa ko‘rsatiladi.

Buyruqlarni faqat `.env`dagi `ADMINS` ishlata oladi.
