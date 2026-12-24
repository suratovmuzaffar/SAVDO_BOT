# Savdo bot

- `/start USER USER NARX` - 1-qatnashchi sotuvchi, 2-qatnashchi oluvchi.
- `/start USER s USER o NARX` - rollarni aniq ko‘rsatish. `s` — sotuvchi, `o` — oluvchi.
- `/start USER o USER s NARX` - rollarni teskari tartibda ko‘rsatish.
- Narxni `100000`, `100.000`, `100,000` yoki shaxsiy chatda `100 000 so‘m` ko‘rinishida kiriting. Barchasi `100 000 so‘m` sifatida ko‘rsatiladi. Narx musbat butun so‘m bo‘lishi kerak; `1` so‘m ham qabul qilinadi.
- Oddiy foydalanuvchilar savdoni botning shaxsiy chatida `/start` → `🛍 Savdo boshlash` orqali ochadi. Guruhdagi `/start USER USER NARX` orqali savdo ochish faqat adminlar uchun.
- Guruhdagi savdo va boshqaruv buyruqlarini faqat `.env`dagi `ADMINS` ishlatadi. Guruh egasi yoki boshqa Telegram admini bo‘lishning o‘zi ruxsat bermaydi. To‘lov tasdig‘i uchun `/confirm` alohida bajariladi.
- `/status` - savdo holati va boshlangan sana/vaqt.
- `/end RAQAM` yoki qatnashchi xabariga reply qilib `/end` - savdoni yakunlaydi.
- `/cancel RAQAM` yoki qatnashchi xabariga reply qilib `/cancel` - savdoni bekor qiladi; faol savdoda vaqtinchalik adminliklarni ham olib tashlaydi.
- Chek yoki oluvchining xabariga reply qilib `/confirm`, yoxud `/confirm RAQAM` - to‘lovni tasdiqlab savdoni `SAVDODA` bosqichiga o‘tkazadi.
- `/id` - faqat bot adminlari uchun: o‘z ID sini ko‘rsatadi; `/id @username` yoki foydalanuvchi xabariga reply qilib `/id` - bot taniydigan foydalanuvchining ID sini chiqaradi.
- Shaxsiy chatdagi `/start` oddiy foydalanuvchiga `🛍 Savdo boshlash` tugmasini chiqaradi. `.env`dagi `ADMINS` uchun qo‘shimcha `🛍 Savdo boshlash (Admin)` va `⚙️ Admin sozlamalari` tugmalari bor.

## Shaxsiy chatda savdo ochish

1. `🛍 Savdo boshlash` tugmasini bosing.
2. Savdoga ochiq ruxsatli guruh bitta bo‘lsa u avtomatik tanlanadi; ikki yoki undan ko‘p bo‘lsa guruhni tanlang. Bloklangan va ruxsat berilmagan guruhlar ko‘rsatilmaydi.
3. `Men sotuvchiman` yoki `Men oluvchiman` tugmasidan o‘z rolingizni tanlang. Sherigingizga ikkinchi rol beriladi. Sherikning username yoki IDsi so‘ralmaydi.
4. Summa so‘raladigan xabarda `.env`dagi `SERVICE_FEE_PERCENT` bo‘yicha xizmat haqi foizi va u narx ustiga qo‘shilishi oldindan ko‘rsatiladi. Jami to‘lovni oluvchi to‘laydi.
5. Summani bir marta yuboring. Bot narx, xizmat haqi, jami summa va `📤 Sherikka yuborish` tugmasi bor kartani chiqaradi. Taklif havolasi xabar matnida ko‘rsatilmaydi va bu bosqichda savdo raqami berilmaydi. Noto‘g‘ri summa kiritilsa, shu bosqichda qayta kiritish mumkin.
6. `📤 Sherikka yuborish` tugmasi orqali taklifni sherigingizga yuboring. U havolani ochib botdagi Start tugmasini bosgach savdoga qo‘shiladi; shunda savdo raqami ajratilib, tanlangan guruhda savdo boshlanadi. Bekor qilingan yoki muddati o‘tgan yangi takliflar savdo raqamini band qilmaydi.

Taklif kartasi `✨ SAVDO ⚪️ CHAQIRUVDA` shablonida chiqadi: rol, narx, xizmat haqi, jami to‘lov va 30 daqiqalik muddat ko‘rsatiladi. Sizga ko‘rsatilgan xabarda taklif havolasi bo‘lmaydi; `📤 Sherikka yuborish` tugmasi sherigingizga shu shablon va oxirida `🔗 Havola: ...` matnini tayyorlaydi. Rol har bir qatnashchiga mos ko‘rsatiladi.

Guruh taklif kartasining ichida `👥 Savdo guruh: ...` qatorida ko‘rsatiladi, alohida guruh tugmasi yo‘q. Shu qator sherikka yuboriladigan matnda ham bor. Bot kartasida guruh nomi havolali, Telegram ulashish matnida esa nom yonida guruh havolasi ko‘rsatiladi. Ochiq guruh uchun username ishlatiladi; yopiq guruh uchun botning mavjud taklif havolasi olinadi yoki yangi havola yaratiladi. Yopiq guruhda havola yaratish uchun botda a’zo taklif qilish huquqi bo‘lishi kerak.

Taklif havolasi bir martalik va 30 daqiqa amal qiladi. Uni birinchi ochgan boshqa foydalanuvchi sherik bo‘ladi, shuning uchun havolani faqat kerakli sherigingizga yuboring. Havola egasining o‘zi ochishi havolani ishlatib qo‘ymaydi. Ikkala qatnashchi ham guruhda bo‘lishi kerak; a’zo bo‘lmagan sherikka qo‘shilish va qayta tekshirish ko‘rsatmasi chiqadi. Boshqa odam ishlatgan, bekor qilingan yoki muddati o‘tgan havola bilan yangi qatnashchi qo‘shilmaydi.

Sherik havola orqali qo‘shilgach, ikkala qatnashchiga tanlangan guruhda vaqtinchalik adminlik beriladi. Sotuvchiga `SOTUVCHI #RAQAM`, oluvchiga `OLUVCHI #RAQAM` unvoni qo‘yiladi va savdo darhol to‘lov bosqichiga o‘tadi. Guruhdagi xabarda ikkala qatnashchining bosiladigan profil havolalari ko‘rsatiladi. Oddiy foydalanuvchi va admin yaratgan yangi savdolarda qo‘shimcha tasdiqlash bloki yoki `Roziman` tugmasi chiqmaydi. Pul tushganini admin `/confirm` orqali alohida tasdiqlaydi.

Sherik kutilayotganda `🔗 Taklif havolam` bilan havolani qayta olish, `🗑 Taklifni bekor qilish` yoki shaxsiy `/cancel` bilan uni bekor qilish mumkin. Har bir foydalanuvchida bir vaqtning o‘zida bitta faol kutayotgan taklif bo‘ladi. Sherik qo‘shilgandan keyin ochilgan savdoni guruhda admin boshqaradi.

Savdo shaklini to‘ldirish davomida `⬅️ Orqaga` bilan oldingi bosqichga qaytish, `❌ Bekor qilish` yoki shaxsiy chatdagi `/cancel` bilan shaklni bekor qilish mumkin. `/start` shaklni tozalab bosh menyuga qaytaradi. Tugallanmagan shakl bot restartida tozalanadi; yaratilgan taklif havolalari va ochilgan savdolar esa saqlanadi. Taklif yaratilgandagi xizmat haqi keyin sozlama o‘zgarsa ham ushbu taklif uchun saqlanadi.

## Admin ikki qatnashchi uchun savdo ochishi

1. `.env`dagi admin `🛍 Savdo boshlash (Admin)` tugmasini bosadi.
2. Guruh bitta bo‘lsa avtomatik olinadi, bir nechta bo‘lsa tanlanadi.
3. Faqat summa so‘raladi. Adminning sotuvchi yoki oluvchi ekanligi so‘ralmaydi; u ushbu savdoni tashkil qiladi.
4. Chaqiruv kartasida `🛒 Oluvchiga yuborish` va `🧑‍💼 Sotuvchiga yuborish` tugmalari chiqadi. Har biri alohida rolga bog‘langan taklif havolasini yuboradi; yuboriladigan xabarda mos rol ko‘rsatiladi.
5. Birinchi qatnashchi qo‘shilganda ikkinchisi kutiladi. Ikkalasi o‘z havolasi bilan qo‘shilgach, savdo raqami beriladi, ikkala qatnashchiga vaqtinchalik adminlik beriladi va guruhda savdo boshlanadi. Tashkilotchi admin savdo qatnashchisi hisoblanmaydi.

Bir odam ikkala rolni egallay olmaydi va band rolga boshqa odam qo‘shila olmaydi. Qatnashchilar guruhda bo‘lishi kerak. Ikkala havola 30 daqiqa amal qiladi; admin taklifni bekor qilsa ikkovi ham ishlamaydi. Qisman qo‘shilgan qatnashchi va havolalar restartdan keyin saqlanadi. Savdo hali boshlanmagan bo‘lsa, tashkilotchining `.env`dagi adminlik ruxsati olib tashlangach uning admin takliflariga yangi qatnashchi qo‘shilmaydi.

## Boshqaruv ruxsatlari

Yagona boshqaruv ruxsati `.env`dagi `ADMINS` ro‘yxatidir. Telegram guruhidagi `creator`, `administrator` maqomi yoki `can_promote_members` huquqi botni boshqarishga ruxsat bermaydi. `.env`dagi admin guruhda oddiy a’zo bo‘lsa ham `/start ...`, `/confirm`, `/end`, `/cancel`, `/status`, `/id` va guruhdagi `/help` buyruqlarini ishlata oladi. Anonim guruh nomidan yuborilgan buyruqning haqiqiy egasini tekshirib bo‘lmagani uchun admin buyruqlarini shaxsiy profilingiz nomidan yuboring.

Botning o‘z Telegram huquqlari alohida tekshiriladi. Qatnashchiga vaqtinchalik adminlik berish va uni qaytarib olish uchun bot guruhda admin va `can_promote_members` huquqiga ega bo‘lishi kerak. Bot huquqi yetishmasa, xabar aynan botning huquqiga tegishli bo‘ladi. `.env`dagi adminning Telegram admini emasligi sabab boshqaruv rad etilmaydi.

Savdo qatnashchisi avvaldan guruh administratori yoki egasi bo‘lsa, uning huquq va unvoni o‘zgartirilmaydi. Savdo uchun yangi berilgan vaqtinchalik adminliklar alohida saqlanadi va yakunda faqat ular olinadi. Olib tashlashda xato bo‘lsa, yozuv saqlanadi va admin `/cancel` yoki `/end` orqali qayta urinishi mumkin. Bu ma’lumot restartdan keyin ham saqlanadi.

Oddiy foydalanuvchi shaxsiy `/start`, yordam, o‘z shakli yoki hali ishlatilmagan taklifini `/cancel` qilish hamda odatiy savdo havolalari bilan ishlashni davom ettiradi. Bu amallar unga boshqalarning savdosini boshqarish ruxsatini bermaydi.

## Savdoga guruh qo‘shish

1. Botni kerakli guruhga admin qilib qo‘shing va `can_promote_members` (admin qo‘shish) huquqini bering.
2. Botga shaxsiy chatda `/start` yuboring → `⚙️ Admin sozlamalari` → `👥 Ruxsat berilgan guruhlar` → `+ Guruh qo‘shish`.
3. `📂 Guruhni tanlash` tugmasi orqali guruhni tanlang. Yoki guruh IDsi (`-100...`), `@username`, ochiq `https://t.me/username` havolasini yuboring. Yopiq guruhni tanlash tugmasi yoki ID orqali kiriting; taklif havolasi ishlatilmaydi.
4. Bot o‘zining adminlik huquqlarini tekshiradi va guruhni ruxsat ro‘yxatiga saqlaydi. Shundan keyin guruhda ishlaydi.

Ruxsat ro‘yxatiga qo‘lda qo‘shilmagan guruhlarda bot hech qanday buyruq, xabar yoki tugmaga javob bermaydi. Botni shunchaki guruhga qo‘shish yoki admin qilish ruxsat bermaydi. Oldingi avtomatik topilgan guruhlar ham yangidan qo‘lda qo‘shilishi kerak. Ruxsatlar restartdan keyin saqlanadi.

Guruhlar ro‘yxatining pastida doim `+ Guruh qo‘shish` bor. Guruhni tanlab yangi savdolarni bloklash/ochish, ruxsatni olib tashlash yoki guruhdan chiqish mumkin. Yopilmagan savdolari bor guruhdan ruxsatni olib tashlash yoki chiqishdan oldin savdolarni yakunlang.

`.env`dagi `SERVICE_FEE_PERCENT=10` xizmat haqini 10% qilib belgilaydi. Savdo tasdiqlangach, to‘lov xabarida narx, xizmat haqi va jami summa ko‘rsatiladi.

To‘lov kartalarini `.env`da sozlang: `HUMO`, `UZCARD`, `VISA` qiymatlariga karta raqamini, `HUMO_NAME`, `UZCARD_NAME`, `VISA_NAME` qiymatlariga karta egasining ismini yozing. Telefon raqamlarini mos ravishda `HUMO_PAYMENT_PHONE`, `UZCARD_PAYMENT_PHONE`, `VISA_PAYMENT_PHONE` qiymatlarida belgilang. Har bir karta uchun telefonni alohida ko‘rsatish mumkin. Raqami bo‘sh qoldirilgan karta to‘lov xabarida chiqmaydi. Savdo holati o‘zgarganda karta ma’lumotlari yashiriladi.

`.env`dagi `ADMINS` — ruxsatli guruhlarni bot orqali nazorat qiladigan yagona bot adminlari; ular Telegram guruhida alohida admin bo‘lishi shart emas. Boshqa guruh administratorlari va guruh egasi `.env`ga kiritilmagan bo‘lsa, boshqaruv buyruqlarini ishlata olmaydi. Har bir savdo guruhida bot administrator va `can_promote_members` huquqiga ega bo‘lishi kerak. Admin sozlamalari paneli faqat `.env`dagi `ADMINS` IDlariga ko‘rinadi. Guruh bloklansa, yangi savdo ochilmaydi; mavjud savdolarni boshqarish mumkin.
