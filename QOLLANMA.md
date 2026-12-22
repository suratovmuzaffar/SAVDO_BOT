# Savdo bot

- `/start USER USER NARX` - 1-qatnashchi sotuvchi, 2-qatnashchi oluvchi.
- `/start USER s USER o NARX` - rollarni aniq ko‘rsatish. `s` — sotuvchi, `o` — oluvchi.
- `/start USER o USER s NARX` - rollarni teskari tartibda ko‘rsatish.
- Narxni `100000` yoki `100.000` ko‘rinishida kiriting.
- `/status` - savdo holati va boshlangan sana/vaqt.
- `/end RAQAM` - savdoni darhol yakunlaydi va ikki ishtirokchidan 1–5 yulduz bilan baholashni so‘raydi.
- `/cancel RAQAM` - savdoni bekor qiladi. Faol savdoda bot qatnashchilarning vaqtinchalik adminligini ham olib tashlaydi.
- Chek xabariga reply qilib `/confirm` yuborish - savdoni `SAVDODA` bosqichiga o‘tkazish. Bir xaridorning bir nechta savdosi to‘lovda bo‘lsa, `/confirm RAQAM` yozing.

`.env`dagi `SERVICE_FEE_PERCENT=10` xizmat haqini 10% qilib belgilaydi. Savdo tasdiqlangach, to‘lov xabarida narx, xizmat haqi va jami summa ko‘rsatiladi.

Buyruqlarni faqat `.env`dagi `ADMINS` ishlata oladi.
