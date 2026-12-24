# Savdo bot

- `/boshlash OLUVCHI_ID SOTUVCHI_ID NARX` — birinchi ID doim oluvchi, ikkinchi ID sotuvchi. `o/s` belgilari ishlatilmaydi. Misol: `/boshlash 123456789 987654321 100000`.
- `/yordam` — qo‘llanma. `/holat` — savdolar holati.
- Narxni faqat son bilan: `100000`, `100.000`, `100,000` yoki `100 000` ko‘rinishida kiriting. Harf, `so‘m`, `UZS` va boshqa matn qabul qilinmaydi. Natija `100 000 so‘m` sifatida ko‘rsatiladi. Narx musbat butun so‘m bo‘lishi kerak; `1` so‘m ham qabul qilinadi.
- Oddiy foydalanuvchilar savdoni botning shaxsiy chatida `/boshlash` → `🛍 Savdo boshlash` orqali ochadi. Guruhdagi `/boshlash USER USER NARX` orqali savdo ochish faqat adminlar uchun.
- Guruhdagi savdo va boshqaruv buyruqlarini faqat `.env`dagi `ADMINS` ishlatadi. Guruh egasi yoki boshqa Telegram admini bo‘lishning o‘zi ruxsat bermaydi. To‘lov tasdig‘i uchun `/tushdi` alohida bajariladi.
- `/holat` - savdo holati va boshlangan sana/vaqt.
- `/tugatish [ID]` yoki qatnashchi xabariga reply qilib `/tugatish` — faol yoki xatoli savdoni yakunlaydi, vaqtinchalik adminliklarni oladi.
- `/tushmadi [ID]` yoki qatnashchi/savdo xabariga reply qilib `/tushmadi` — faqat to‘lov bosqichidagi savdoni bekor qiladi va vaqtinchalik adminliklarni oladi.
- `/tushdi [ID]` yoki qatnashchi/chek/savdo xabariga reply qilib `/tushdi` — faqat to‘lov bosqichida ishlaydi va savdoni `SAVDODA` bosqichiga o‘tkazadi.
- `ID` savdo raqami yoki qatnashchining Telegram IDsi bo‘lishi mumkin. Bir xil son ikkala ma’noga mos kelsa, savdo raqami ustun. `#RAQAM` faqat savdo raqamini bildiradi. Guruhda bitta mos faol savdo bo‘lsa IDni yozmaslik ham mumkin; bir nechta mos savdo bo‘lsa bot aniqlik so‘raydi.
- `/tushdi`dan keyin `/tushmadi` ishlamaydi. Xatoli savdoda adminlikni olishni qayta urinish uchun `/tugatish ID` ishlatiladi. Inglizcha boshqaruv aliaslari ham shu cheklovlarga bo‘ysunadi.
- Shaxsiy chatdagi `/boshlash` oddiy foydalanuvchiga `🛍 Savdo boshlash` tugmasini chiqaradi. `.env`dagi `ADMINS` uchun qo‘shimcha `🛍 Savdo boshlash (Admin)` va `⚙️ Admin sozlamalari` tugmalari bor.

## Shaxsiy chatda savdo ochish

1. `🛍 Savdo boshlash` tugmasini bosing.
2. Savdoga ochiq ruxsatli guruh bitta bo‘lsa u avtomatik tanlanadi; ikki yoki undan ko‘p bo‘lsa guruhni tanlang. Bloklangan va ruxsat berilmagan guruhlar ko‘rsatilmaydi.
3. `Men sotuvchiman` yoki `Men oluvchiman` tugmasidan o‘z rolingizni tanlang. Sherigingizga ikkinchi rol beriladi. Sherikning username yoki IDsi so‘ralmaydi.
4. Summa so‘raladigan xabarda `.env`dagi `SERVICE_FEE_PERCENT` bo‘yicha xizmat haqi foizi va u narx ustiga qo‘shilishi oldindan ko‘rsatiladi. Jami to‘lovni oluvchi to‘laydi.
5. Summani bir marta yuboring. Bot narx, xizmat haqi, jami summa va `📤 Sherikka yuborish` tugmasi bor kartani chiqaradi. Shu paytda yagona savdo raqami ajratiladi: `✨ SAVDO #1 ⚪️ CHAQIRUVDA`. Taklif havolasi yaratuvchining xabar matnida ko‘rsatilmaydi. Noto‘g‘ri summa kiritilsa, shu bosqichda qayta kiritish mumkin.
6. `📤 Sherikka yuborish` tugmasi orqali taklifni sherigingizga yuboring. U havolani ochib botdagi Start tugmasini bosgach savdoga qo‘shiladi; tanlangan guruhda savdo taklifdagi raqam bilan boshlanadi. Raqam barcha chaqiruv shablonlarida bir xil. Bekor qilingan yoki muddati o‘tgan takliflarning raqamlari qayta ishlatilmaydi; hisoblagich restartdan keyin ham davom etadi.

Taklif kartasi `✨ SAVDO ⚪️ CHAQIRUVDA` shablonida chiqadi: rol, narx, xizmat haqi, jami to‘lov va 30 daqiqalik muddat ko‘rsatiladi. Sizga ko‘rsatilgan xabarda taklif havolasi bo‘lmaydi; `📤 Sherikka yuborish` tugmasi sherigingizga shu shablon va oxirida `🔗 Havola: ...` matnini tayyorlaydi. Rol har bir qatnashchiga mos ko‘rsatiladi.

Guruh taklif kartasining ichida `👥 Savdo guruh: ...` qatorida ko‘rsatiladi, alohida guruh tugmasi yo‘q. Shu qator sherikka yuboriladigan matnda ham bor. Bot kartasida guruh nomi havolali, Telegram ulashish matnida esa nom yonida guruh havolasi ko‘rsatiladi. Ochiq guruh uchun username ishlatiladi; yopiq guruh uchun botning mavjud taklif havolasi olinadi yoki yangi havola yaratiladi. Yopiq guruhda havola yaratish uchun botda a’zo taklif qilish huquqi bo‘lishi kerak.

Taklif havolasi bir martalik va 30 daqiqa amal qiladi. Uni birinchi ochgan boshqa foydalanuvchi sherik bo‘ladi, shuning uchun havolani faqat kerakli sherigingizga yuboring. Havola egasining o‘zi ochishi havolani ishlatib qo‘ymaydi. Ikkala qatnashchi ham guruhda bo‘lishi kerak; a’zo bo‘lmagan sherikka qo‘shilish va qayta tekshirish ko‘rsatmasi chiqadi. Boshqa odam ishlatgan, bekor qilingan yoki muddati o‘tgan havola bilan yangi qatnashchi qo‘shilmaydi.

Sherik havola orqali qo‘shilgach, ikkala qatnashchiga tanlangan guruhda vaqtinchalik adminlik beriladi. Sotuvchiga `SOTUVCHI #RAQAM`, oluvchiga `OLUVCHI #RAQAM` unvoni qo‘yiladi va savdo darhol to‘lov bosqichiga o‘tadi. Guruhdagi xabarda ikkala qatnashchining bosiladigan profil havolalari ko‘rsatiladi. Oddiy foydalanuvchi va admin yaratgan yangi savdolarda qo‘shimcha tasdiqlash bloki yoki `Roziman` tugmasi chiqmaydi. Pul tushganini admin `/tushdi` orqali alohida tasdiqlaydi.

Sherik kutilayotganda `🔗 Taklif havolam` bilan havolani qayta olish, `🗑 Taklifni bekor qilish` yoki shaxsiy `/bekor` bilan uni bekor qilish mumkin. Har bir foydalanuvchida bir vaqtning o‘zida bitta faol kutayotgan taklif bo‘ladi. Sherik qo‘shilgandan keyin ochilgan savdoni guruhda admin boshqaradi.

Savdo shaklini to‘ldirish davomida `⬅️ Orqaga` bilan oldingi bosqichga qaytish, `❌ Bekor qilish` yoki shaxsiy chatdagi `/bekor` bilan shaklni bekor qilish mumkin. `/boshlash` shaklni tozalab bosh menyuga qaytaradi. Telegram taklif havolalari uchun `/start` ham saqlangan. Tugallanmagan shakl bot restartida tozalanadi; yaratilgan taklif havolalari va ochilgan savdolar esa saqlanadi. Taklif yaratilgandagi xizmat haqi keyin sozlama o‘zgarsa ham ushbu taklif uchun saqlanadi.

## Admin ikki qatnashchi uchun savdo ochishi

1. `.env`dagi admin `🛍 Savdo boshlash (Admin)` tugmasini bosadi.
2. Guruh bitta bo‘lsa avtomatik olinadi, bir nechta bo‘lsa tanlanadi.
3. Faqat summa so‘raladi. Adminning sotuvchi yoki oluvchi ekanligi so‘ralmaydi; u ushbu savdoni tashkil qiladi.
4. Chaqiruv kartasida `🛒 Oluvchiga yuborish` va `🧑‍💼 Sotuvchiga yuborish` tugmalari chiqadi. Har biri alohida rolga bog‘langan taklif havolasini yuboradi; yuboriladigan xabarda mos rol ko‘rsatiladi.
5. Taklif yaratilganda savdo raqami ajratiladi; admin, oluvchi va sotuvchi uchun chaqiruv xabarlarida shu raqam ko‘rsatiladi. Birinchi qatnashchi qo‘shilganda ikkinchisi kutiladi. Ikkalasi o‘z havolasi bilan qo‘shilgach, savdo o‘sha raqamda boshlanadi va ikkala qatnashchiga vaqtinchalik adminlik beriladi. Tashkilotchi admin savdo qatnashchisi hisoblanmaydi.

Bir odam ikkala rolni egallay olmaydi va band rolga boshqa odam qo‘shila olmaydi. Qatnashchilar guruhda bo‘lishi kerak. Ikkala havola 30 daqiqa amal qiladi; admin taklifni bekor qilsa ikkovi ham ishlamaydi. Qisman qo‘shilgan qatnashchi va havolalar restartdan keyin saqlanadi. Savdo hali boshlanmagan bo‘lsa, tashkilotchining `.env`dagi adminlik ruxsati olib tashlangach uning admin takliflariga yangi qatnashchi qo‘shilmaydi.

## Boshqaruv ruxsatlari

Yagona boshqaruv ruxsati `.env`dagi `ADMINS` ro‘yxatidir. Telegram guruhidagi `creator`, `administrator` maqomi yoki `can_promote_members` huquqi botni boshqarishga ruxsat bermaydi. `.env`dagi admin guruhda oddiy a’zo bo‘lsa ham `/boshlash ...`, `/tushdi`, `/tugatish`, `/tushmadi`, `/holat` va guruhdagi `/yordam` buyruqlarini ishlata oladi. Anonim guruh nomidan yuborilgan buyruqning haqiqiy egasini tekshirib bo‘lmagani uchun admin buyruqlarini shaxsiy profilingiz nomidan yuboring.

Botning o‘z Telegram huquqlari alohida tekshiriladi. Qatnashchiga vaqtinchalik adminlik berish va uni qaytarib olish uchun bot guruhda admin va `can_promote_members` huquqiga ega bo‘lishi kerak. Bot huquqi yetishmasa, xabar aynan botning huquqiga tegishli bo‘ladi. `.env`dagi adminning Telegram admini emasligi sabab boshqaruv rad etilmaydi.

Savdo qatnashchisi avvaldan guruh administratori yoki egasi bo‘lsa, uning huquq va unvoni o‘zgartirilmaydi. Savdo uchun yangi berilgan vaqtinchalik adminliklar alohida saqlanadi va yakunda faqat ular olinadi. Olib tashlashda xato bo‘lsa, yozuv saqlanadi va admin `/tugatish` orqali qayta urinishi mumkin. Bu ma’lumot restartdan keyin ham saqlanadi.

Oddiy foydalanuvchi shaxsiy `/boshlash`, `/yordam`, o‘z shakli yoki hali ishlatilmagan taklifini `/bekor` qilish hamda odatiy savdo havolalari bilan ishlashni davom ettiradi. Bu amallar unga boshqalarning savdosini boshqarish ruxsatini bermaydi.

## Savdoga guruh qo‘shish

Savdo yakunlanganda bot bergan vaqtinchalik adminlik va `OLUVCHI #...` / `SOTUVCHI #...` unvonlari tozalanadi, natija Telegram orqali qayta tekshiriladi. Avvaldan mavjud doimiy adminlarning huquqlari va unvonlari saqlanadi. Tozalash bajarilmasa, bot xatolikni bildiradi va qayta urinish uchun yozuvni saqlaydi. Bot huquqlarini tiklab, `/tugatish SAVDO_RAQAMI` yuboring; bu buyruq oldin yakunlangan savdodan qolgan adminlikni ham tekshiradi va baholarni o‘chirmaydi. Restartda ruxsatli guruhlardagi yakunlangan savdolardan qolgan vaqtinchalik adminlik avtomatik tekshiriladi.

1. Botni kerakli guruhga admin qilib qo‘shing va `can_promote_members` (admin qo‘shish) huquqini bering.
2. Botga shaxsiy chatda `/boshlash` yuboring → `⚙️ Admin sozlamalari` → `👥 Ruxsat berilgan guruhlar` → `+ Guruh qo‘shish`.
3. `📂 Guruhni tanlash` tugmasi orqali guruhni tanlang. Yoki guruh IDsi (`-100...`), `@username`, ochiq `https://t.me/username` havolasini yuboring. Yopiq guruhni tanlash tugmasi yoki ID orqali kiriting; taklif havolasi ishlatilmaydi.
4. Bot o‘zining adminlik huquqlarini tekshiradi va guruhni ruxsat ro‘yxatiga saqlaydi. Shundan keyin guruhda ishlaydi.

Ruxsat ro‘yxatiga qo‘lda qo‘shilmagan guruhlarda bot hech qanday buyruq, xabar yoki tugmaga javob bermaydi. Botni shunchaki guruhga qo‘shish yoki admin qilish ruxsat bermaydi. Oldingi avtomatik topilgan guruhlar ham yangidan qo‘lda qo‘shilishi kerak. Ruxsatlar restartdan keyin saqlanadi.

Guruhlar ro‘yxatining pastida doim `+ Guruh qo‘shish` bor. Guruhni tanlab yangi savdolarni bloklash/ochish, ruxsatni olib tashlash yoki guruhdan chiqish mumkin. Yopilmagan savdolari bor guruhdan ruxsatni olib tashlash yoki chiqishdan oldin savdolarni yakunlang.

`.env`dagi `SERVICE_FEE_PERCENT=10` xizmat haqini 10% qilib belgilaydi. `SERVICE_FEE_MIN=10000` — minimal xizmat haqi: hisoblangan foiz 10 000 so‘mdan kam bo‘lsa, 10 000 so‘m olinadi. Masalan, 50 000 so‘mlik savdo uchun xizmat haqi 10 000, jami 60 000 so‘m; 200 000 so‘mlik savdo uchun xizmat haqi 20 000, jami 220 000 so‘m. Bu savdo narxining minimal chegarasi emas. Minimal xizmat haqini o‘zgartirish uchun `SERVICE_FEE_MIN`ni yangilab botni qayta ishga tushiring; `0` minimal xizmat haqini o‘chiradi. Avval yaratilgan taklif va savdolarda kelishilgan xizmat haqi saqlanadi. Summa kiritishdan oldin foiz va minimal xizmat haqi ko‘rsatiladi.

To‘lov kartalarini `.env`da sozlang: `HUMO`, `UZCARD`, `VISA` qiymatlariga karta raqamini, `HUMO_NAME`, `UZCARD_NAME`, `VISA_NAME` qiymatlariga karta egasining ismini yozing. Telefon raqamlarini mos ravishda `HUMO_PAYMENT_PHONE`, `UZCARD_PAYMENT_PHONE`, `VISA_PAYMENT_PHONE` qiymatlarida belgilang. Har bir karta uchun telefonni alohida ko‘rsatish mumkin. Raqami bo‘sh qoldirilgan karta to‘lov xabarida chiqmaydi. Savdo holati o‘zgarganda karta ma’lumotlari yashiriladi.

`.env`dagi `ADMINS` — ruxsatli guruhlarni bot orqali nazorat qiladigan yagona bot adminlari; ular Telegram guruhida alohida admin bo‘lishi shart emas. Boshqa guruh administratorlari va guruh egasi `.env`ga kiritilmagan bo‘lsa, boshqaruv buyruqlarini ishlata olmaydi. Har bir savdo guruhida bot administrator va `can_promote_members` huquqiga ega bo‘lishi kerak. Admin sozlamalari paneli faqat `.env`dagi `ADMINS` IDlariga ko‘rinadi. Guruh bloklansa, yangi savdo ochilmaydi; mavjud savdolarni boshqarish mumkin.
