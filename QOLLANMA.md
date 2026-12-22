# Savdo bot

- `/start USER USER NARX` - 1-qatnashchi sotuvchi, 2-qatnashchi oluvchi.
- `/start USER s USER o NARX` - rollarni aniq ko‘rsatish. `s` — sotuvchi, `o` — oluvchi.
- `/start USER o USER s NARX` - rollarni teskari tartibda ko‘rsatish.
- Narxni `100000` yoki `100.000` ko‘rinishida kiriting.
- `/status` - savdo holati va boshlangan sana/vaqt.
- `/end RAQAM` yoki qatnashchi xabariga reply qilib `/end` - savdoni yakunlaydi.
- `/cancel RAQAM` yoki qatnashchi xabariga reply qilib `/cancel` - savdoni bekor qiladi; faol savdoda vaqtinchalik adminliklarni ham olib tashlaydi.
- Chek yoki oluvchining xabariga reply qilib `/confirm`, yoxud `/confirm RAQAM` - to‘lovni tasdiqlab savdoni `SAVDODA` bosqichiga o‘tkazadi.
- `/id` - o‘z ID sini ko‘rsatadi; `/id @username` yoki foydalanuvchi xabariga reply qilib `/id` - bot taniydigan foydalanuvchining ID sini chiqaradi.
- Bot adminining shaxsiy chatidagi `/start` tugmasidan admin sozlamalariga kiriladi: guruhlar ro‘yxati, bot huquqlari, yangi savdoni bloklash/ochish va guruhdan chiqish.

`.env`dagi `SERVICE_FEE_PERCENT=10` xizmat haqini 10% qilib belgilaydi. Savdo tasdiqlangach, to‘lov xabarida narx, xizmat haqi va jami summa ko‘rsatiladi.

To‘lov kartalarini `.env`da sozlang: `HUMO`, `UZCARD`, `VISA` qiymatlariga karta raqamini, `HUMO_NAME`, `UZCARD_NAME`, `VISA_NAME` qiymatlariga karta egasining ismini yozing. Telefon raqamlarini mos ravishda `HUMO_PAYMENT_PHONE`, `UZCARD_PAYMENT_PHONE`, `VISA_PAYMENT_PHONE` qiymatlarida belgilang. Har bir karta uchun telefonni alohida ko‘rsatish mumkin. Raqami bo‘sh qoldirilgan karta to‘lov xabarida chiqmaydi. Savdo holati o‘zgarganda karta ma’lumotlari yashiriladi.

`.env`dagi `ADMINS` — barcha guruhlarni bot orqali nazorat qiladigan global bot adminlari; ular Telegram guruhida alohida admin bo‘lishi shart emas. Boshqa foydalanuvchi savdo buyruqlarini faqat o‘zi admin bo‘lgan guruhda, `can_promote_members` huquqi bilan ishlata oladi. Har bir savdo guruhida bot ham administrator va `can_promote_members` huquqiga ega bo‘lishi kerak. Admin sozlamalari paneli faqat `.env`dagi `ADMINS` IDlariga ko‘rinadi. Guruh bloklansa, yangi `/start` savdosi ochilmaydi; mavjud savdolarni boshqarish mumkin.
