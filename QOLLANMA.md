# Savdo bot

- `/start USER USER NARX` - 1-qatnashchi sotuvchi, 2-qatnashchi oluvchi.
- `/start USER s USER o NARX` - rollarni aniq ko‘rsatish. `s` — sotuvchi, `o` — oluvchi.
- `/start USER o USER s NARX` - rollarni teskari tartibda ko‘rsatish.
- Narxni `100000` yoki `100.000` ko‘rinishida kiriting.
- Ruxsat berilgan, yangi savdolar bloklanmagan guruhda oddiy foydalanuvchilar ham `/start USER USER NARX` orqali savdo ochishi mumkin. Oddiy foydalanuvchi ochsa, ikkala qatnashchi ham `Roziman` tugmasini bosmaguncha adminlik berilmaydi va to‘lov bosqichi boshlanmaydi. Buyruq yuborishning o‘zi rozilik hisoblanmaydi.
- `.env`dagi admin, guruh egasi yoki `can_promote_members` huquqiga ega guruh admini savdo ochsa, rozilik tugmasi chiqmaydi: bot qatnashchilarga vaqtinchalik adminlik berib, savdoni darhol to‘lov bosqichiga o‘tkazadi. Bu to‘lov tasdiqlandi degani emas; `/confirm` alohida bajariladi.
- `/status` - savdo holati va boshlangan sana/vaqt.
- `/end RAQAM` yoki qatnashchi xabariga reply qilib `/end` - savdoni yakunlaydi.
- `/cancel RAQAM` yoki qatnashchi xabariga reply qilib `/cancel` - savdoni bekor qiladi; faol savdoda vaqtinchalik adminliklarni ham olib tashlaydi.
- Chek yoki oluvchining xabariga reply qilib `/confirm`, yoxud `/confirm RAQAM` - to‘lovni tasdiqlab savdoni `SAVDODA` bosqichiga o‘tkazadi.
- `/id` - o‘z ID sini ko‘rsatadi; `/id @username` yoki foydalanuvchi xabariga reply qilib `/id` - bot taniydigan foydalanuvchining ID sini chiqaradi.
- Bot adminining shaxsiy chatidagi `/start` pastki klaviaturada `⚙️ Admin sozlamalari` menyusini chiqaradi. Menyu faqat `.env`dagi `ADMINS` uchun ishlaydi.

## Savdoga guruh qo‘shish

1. Botni kerakli guruhga admin qilib qo‘shing va `can_promote_members` (admin qo‘shish) huquqini bering.
2. Botga shaxsiy chatda `/start` yuboring → `⚙️ Admin sozlamalari` → `👥 Ruxsat berilgan guruhlar` → `+ Guruh qo‘shish`.
3. `📂 Guruhni tanlash` tugmasi orqali guruhni tanlang. Yoki guruh IDsi (`-100...`), `@username`, ochiq `https://t.me/username` havolasini yuboring. Yopiq guruhni tanlash tugmasi yoki ID orqali kiriting; taklif havolasi ishlatilmaydi.
4. Bot o‘zining adminlik huquqlarini tekshiradi va guruhni ruxsat ro‘yxatiga saqlaydi. Shundan keyin guruhda ishlaydi.

Ruxsat ro‘yxatiga qo‘lda qo‘shilmagan guruhlarda bot hech qanday buyruq, xabar yoki tugmaga javob bermaydi. Botni shunchaki guruhga qo‘shish yoki admin qilish ruxsat bermaydi. Oldingi avtomatik topilgan guruhlar ham yangidan qo‘lda qo‘shilishi kerak. Ruxsatlar restartdan keyin saqlanadi.

Guruhlar ro‘yxatining pastida doim `+ Guruh qo‘shish` bor. Guruhni tanlab yangi savdolarni bloklash/ochish, ruxsatni olib tashlash yoki guruhdan chiqish mumkin. Yopilmagan savdolari bor guruhdan ruxsatni olib tashlash yoki chiqishdan oldin savdolarni yakunlang.

`.env`dagi `SERVICE_FEE_PERCENT=10` xizmat haqini 10% qilib belgilaydi. Savdo tasdiqlangach, to‘lov xabarida narx, xizmat haqi va jami summa ko‘rsatiladi.

To‘lov kartalarini `.env`da sozlang: `HUMO`, `UZCARD`, `VISA` qiymatlariga karta raqamini, `HUMO_NAME`, `UZCARD_NAME`, `VISA_NAME` qiymatlariga karta egasining ismini yozing. Telefon raqamlarini mos ravishda `HUMO_PAYMENT_PHONE`, `UZCARD_PAYMENT_PHONE`, `VISA_PAYMENT_PHONE` qiymatlarida belgilang. Har bir karta uchun telefonni alohida ko‘rsatish mumkin. Raqami bo‘sh qoldirilgan karta to‘lov xabarida chiqmaydi. Savdo holati o‘zgarganda karta ma’lumotlari yashiriladi.

`.env`dagi `ADMINS` — ruxsatli guruhlarni bot orqali nazorat qiladigan global bot adminlari; ular Telegram guruhida alohida admin bo‘lishi shart emas. Oddiy foydalanuvchi savdo ochishi mumkin; `/confirm`, `/end`, `/cancel`, `/status` boshqaruv buyruqlari esa global admin, guruh egasi yoki `can_promote_members` huquqiga ega guruh admini uchun. Har bir savdo guruhida bot ham administrator va `can_promote_members` huquqiga ega bo‘lishi kerak. Admin sozlamalari paneli faqat `.env`dagi `ADMINS` IDlariga ko‘rinadi. Guruh bloklansa, yangi `/start` savdosi ochilmaydi; mavjud savdolarni boshqarish mumkin.
