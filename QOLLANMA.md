# Savdo bot

- `/start USER USER NARX` - 1-qatnashchi sotuvchi, 2-qatnashchi oluvchi.
- `/start USER s USER o NARX` - rollarni aniq ko‘rsatish. `s` — sotuvchi, `o` — oluvchi.
- `/start USER o USER s NARX` - rollarni teskari tartibda ko‘rsatish.
- Narxni `100000` yoki `100.000` ko‘rinishida kiriting.
- Oddiy foydalanuvchilar savdoni botning shaxsiy chatida `/start` → `🛍 Savdo boshlash` orqali ochadi. Guruhdagi `/start USER USER NARX` orqali savdo ochish faqat adminlar uchun.
- `.env`dagi admin, guruh egasi yoki `can_promote_members` huquqiga ega guruh admini savdo ochsa, rozilik tugmasi chiqmaydi: bot qatnashchilarga vaqtinchalik adminlik berib, savdoni darhol to‘lov bosqichiga o‘tkazadi. Bu to‘lov tasdiqlandi degani emas; `/confirm` alohida bajariladi.
- `/status` - savdo holati va boshlangan sana/vaqt.
- `/end RAQAM` yoki qatnashchi xabariga reply qilib `/end` - savdoni yakunlaydi.
- `/cancel RAQAM` yoki qatnashchi xabariga reply qilib `/cancel` - savdoni bekor qiladi; faol savdoda vaqtinchalik adminliklarni ham olib tashlaydi.
- Chek yoki oluvchining xabariga reply qilib `/confirm`, yoxud `/confirm RAQAM` - to‘lovni tasdiqlab savdoni `SAVDODA` bosqichiga o‘tkazadi.
- `/id` - o‘z ID sini ko‘rsatadi; `/id @username` yoki foydalanuvchi xabariga reply qilib `/id` - bot taniydigan foydalanuvchining ID sini chiqaradi.
- Shaxsiy chatdagi `/start` oddiy foydalanuvchiga pastki klaviaturada `🛍 Savdo boshlash` tugmasini, `.env`dagi `ADMINS`ga esa qo‘shimcha `⚙️ Admin sozlamalari` tugmasini chiqaradi.

## Shaxsiy chatda savdo ochish

1. `🛍 Savdo boshlash` tugmasini bosing.
2. Savdoga ochiq ruxsatli guruh bitta bo‘lsa u avtomatik tanlanadi; ikki yoki undan ko‘p bo‘lsa guruhni tanlang. Bloklangan va ruxsat berilmagan guruhlar ko‘rsatilmaydi.
3. Sherigingizning Telegram IDsi, `@username` yoki profil havolasini yuboring. Uning xabarini forward qilish ham mumkin, agar yuboruvchining profili forwardda ochiq bo‘lsa. Username topilmasa, ID yuboring yoki sherigingiz botga `/start` bossin. Ikkala qatnashchi ham tanlangan guruhda bo‘lishi kerak.
4. `Men sotuvchiman` yoki `Men oluvchiman` tugmasidan o‘z rolingizni tanlang. Sherigingizga ikkinchi rol beriladi.
5. Summani kiriting. Bot narx, xizmat haqi va jami summani ko‘rsatadi.
6. Ma’lumotlarni tekshirib `✅ Savdoni boshlash` tugmasini bosing. Shu paytgacha guruhga savdo so‘rovi yuborilmaydi.

Oddiy foydalanuvchi ochgan savdoning rozilik tugmasi tanlangan guruhga yuboriladi. Ikkala qatnashchi ham guruhda `Roziman` tugmasini bosgach, adminlik beriladi va savdo to‘lov bosqichiga o‘tadi. Shaxsiy chatdagi yakuniy tugmani bosish ikki tomon roziligi hisoblanmaydi. Admin ochgan savdo ikki tomon roziligini kutmaydi.

Savdo ochish davomida `⬅️ Orqaga` bilan oldingi bosqichga qaytish, `❌ Bekor qilish` yoki shaxsiy chatdagi `/cancel` bilan jarayonni bekor qilish mumkin. Bu faqat hali yuborilmagan shaklni bekor qiladi; ochilgan savdoni guruhda admin boshqaradi. `/start` shaklni tozalab bosh menyuga qaytaradi. Tugallanmagan shakl bot restartida tozalanadi, ochilgan savdolar esa saqlanadi.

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
