# Savdo bot

- `/boshlash OLUVCHI_ID SOTUVCHI_ID NARX` — birinchi ID doim oluvchi, ikkinchi ID sotuvchi. `o/s` belgilari ishlatilmaydi. Misol: `/boshlash 123456789 987654321 100000`.
- `/yordam` — qo‘llanma. `/holat` — savdolar holati.
- Narxni faqat son bilan: `100000`, `100.000`, `100,000` yoki `100 000` ko‘rinishida kiriting. Harf, `so‘m`, `UZS` va boshqa matn qabul qilinmaydi. Natija `100 000 so‘m` sifatida ko‘rsatiladi. Narx musbat butun so‘m bo‘lishi kerak; `1` so‘m ham qabul qilinadi.
- Oddiy foydalanuvchilar savdoni botning shaxsiy chatidagi `🛍 Savdo boshlash` tugmasi orqali ochadi. `/boshlash` va qolgan boshqaruv buyruqlari barcha chatlarda faqat `.env`dagi adminlar uchun.
- Guruhdagi savdo va boshqaruv buyruqlarini faqat `.env`dagi `ADMINS` ishlatadi. Guruh egasi yoki boshqa Telegram admini bo‘lishning o‘zi ruxsat bermaydi. To‘lov tasdig‘i uchun `/tushdi` alohida bajariladi.
- `/holat` - savdo holati va boshlangan sana/vaqt.
- `/tugatish [ID]` yoki qatnashchi xabariga reply qilib `/tugatish` — faol yoki xatoli savdoni yakunlaydi, vaqtinchalik adminliklarni oladi.
- `/tushmadi [ID]` yoki qatnashchi/savdo xabariga reply qilib `/tushmadi` — faqat to‘lov bosqichidagi savdoni bekor qiladi va vaqtinchalik adminliklarni oladi.
- `/tushdi [ID]` yoki qatnashchi/chek/savdo xabariga reply qilib `/tushdi` — faqat to‘lov bosqichida ishlaydi va savdoni `SAVDODA` bosqichiga o‘tkazadi.
- `ID` savdo raqami yoki qatnashchining Telegram IDsi bo‘lishi mumkin. Bir xil son ikkala ma’noga mos kelsa, savdo raqami ustun. `#RAQAM` faqat savdo raqamini bildiradi. Guruhda bitta mos faol savdo bo‘lsa IDni yozmaslik ham mumkin; bir nechta mos savdo bo‘lsa bot aniqlik so‘raydi.
- `/tushdi`dan keyin `/tushmadi` ishlamaydi. Xatoli savdoda adminlikni olishni qayta urinish uchun `/tugatish ID` ishlatiladi. Inglizcha boshqaruv aliaslari ham shu cheklovlarga bo‘ysunadi.
- Shaxsiy chatda admin va oddiy foydalanuvchi uchun bitta `🛍 Savdo boshlash` tugmasi bor. `.env`dagi `ADMINS` uchun qo‘shimcha `⚙️ Admin sozlamalari` ko‘rsatiladi.

## Shaxsiy chatda savdo ochish

1. `🛍 Savdo boshlash` tugmasini bosing.
2. Savdoga ochiq ruxsatli guruh bitta bo‘lsa u avtomatik tanlanadi; ikki yoki undan ko‘p bo‘lsa guruhni tanlang. Bloklangan va ruxsat berilmagan guruhlar ko‘rsatilmaydi.
3. Faqat summa kiritiladi. Xizmat haqi foizi, minimal xizmat haqi va jami to‘lovni oluvchi to‘lashi oldindan ko‘rsatiladi. Rol, sherikning username yoki IDsi so‘ralmaydi.
4. Taklif yaratiladi va asosiy menyu qaytadi. `✨ SAVDO #1 ⚪️ CHAQIRUVDA` kartasida narx, xizmat haqi, jami, havolali guruh nomi, muddat va pastida bitta umumiy savdo havolasi ko‘rsatiladi. Uning ostida `📤 Sherikka yuborish` tugmasi bor. Ulashiladigan matn ham aynan shu shablonda, rol qatorisiz chiqadi.
5. Havolani ochgan har bir odamga pastki reply menyuda `🛒 Men oluvchiman` va `🧑‍💼 Men sotuvchiman` chiqadi. Havolani shunchaki ochish rolni band qilmaydi. Birinchi qatnashchi rol tugmasini bosgach tanlovi saqlanadi; keyingi odamga faqat bo‘sh rol ko‘rsatiladi. Eski menyudan band rol bosilsa ham rol almashtirilmaydi.
6. Ikkala qatnashchi rolini tanlagach guruhda savdo boshlanadi. Taklifdagi raqam saqlanadi. Bekor qilingan yoki muddati o‘tgan takliflarning raqamlari qayta ishlatilmaydi; hisoblagich restartdan keyin ham davom etadi.

Yaratuvchi avtomatik qatnashchi bo‘lmaydi. O‘zi ham savdoda bo‘lsa havolani ochib rol tanlaydi; vositachi bo‘lsa bitta havolani ikki odamga yuboradi. Admin va oddiy foydalanuvchi uchun jarayon bir xil.

Guruh taklif kartasining ichida `👥 Savdo guruh: ...` qatorida ko‘rsatiladi, alohida guruh tugmasi yo‘q. Shu qator sherikka yuboriladigan matnda ham bor. Bot kartasida guruh nomi havolali, Telegram ulashish matnida esa nom yonida guruh havolasi ko‘rsatiladi. Ochiq guruh uchun username ishlatiladi; yopiq guruh uchun botning mavjud taklif havolasi olinadi yoki yangi havola yaratiladi. Yopiq guruhda havola yaratish uchun botda a’zo taklif qilish huquqi bo‘lishi kerak.

Taklif havolasi 30 daqiqa amal qiladi va ikkita turli qatnashchi uchun ishlaydi. Uni faqat kerakli savdo qatnashchilariga yuboring. Bitta odam ikki rolni ololmaydi. Ikkala qatnashchi ham guruhda bo‘lishi kerak; a’zo bo‘lmagan odamga qo‘shilish va qayta tekshirish ko‘rsatmasi chiqadi. Ikkala rol band bo‘lgan, bekor qilingan yoki muddati o‘tgan taklifga yangi qatnashchi qo‘shilmaydi.

Sherik havola orqali qo‘shilgach, ikkala qatnashchiga tanlangan guruhda vaqtinchalik adminlik beriladi. Sotuvchiga `SOTUVCHI #RAQAM`, oluvchiga `OLUVCHI #RAQAM` unvoni qo‘yiladi va savdo darhol to‘lov bosqichiga o‘tadi. Guruhdagi xabarda ikkala qatnashchining bosiladigan profil havolalari ko‘rsatiladi. Oddiy foydalanuvchi va admin yaratgan yangi savdolarda qo‘shimcha tasdiqlash bloki yoki `Roziman` tugmasi chiqmaydi. Pul tushganini admin `/tushdi` orqali alohida tasdiqlaydi.

Taklif xabarida `📤 Sherikka yuborish` ostida `❌ Bekor qilish` inline tugmasi bor. Taklifni faqat yaratuvchisi bekor qila oladi. Savdo boshlangach yoki taklif bekor qilingach, ikkala tugma barcha saqlangan taklif kartalaridan olib tashlanadi; eski havola va eski rol tanlash menyusi yangi qatnashchi qo‘shmaydi. Pastki asosiy menyuda taklif uchun alohida tugmalar yo‘q. Kutayotgan taklifni `🛍 Savdo boshlash` orqali qayta ko‘rish mumkin. `/bekor` buyrug‘i faqat `.env`dagi adminning o‘z shakli yoki taklifi uchun ishlaydi. Oddiy foydalanuvchi taklif xabaridagi bekor qilish tugmasidan foydalanadi. Har bir foydalanuvchida bitta faol kutayotgan taklif bo‘ladi. Ochilgan savdoni guruhda admin boshqaradi.

Savdo shaklini to‘ldirish davomida `⬅️ Orqaga` bilan oldingi bosqichga qaytish yoki `❌ Bekor qilish` bilan shaklni bekor qilish mumkin. `.env`dagi admin o‘z shaklini `/bekor` bilan ham bekor qila oladi. Tugallanmagan shakl bot restartida tozalanadi; yaratilgan taklif havolalari va ochilgan savdolar esa saqlanadi. Taklif yaratilgandagi xizmat haqi keyin sozlama o‘zgarsa ham ushbu taklif uchun saqlanadi.

Tanlangan rollar diskka saqlanadi. Restartdan keyin havolani qayta ochish orqali davom etish mumkin. Oldingi versiyada yaratilgan rolga bog‘langan takliflar uchun moslik saqlangan; yangi takliflar umumiy bitta havola bilan yaratiladi.

## Boshqaruv ruxsatlari

Guruh moderatsiyasi ham faqat `.env`dagi adminlar uchun:

- `/ogohlantirish USER_ID [sabab]` yoki `/warn USER_ID [sabab]` — ogohlantirish beradi. Ikkinchi ogohlantirishda foydalanuvchi shu guruhdan muddatsiz bloklanadi.
- `/ban USER_ID [sabab]` yoki `/cheklash USER_ID [sabab]` — ogohlantirish kutmasdan guruhdan bloklaydi.
- Foydalanuvchining xabariga reply qilib `/warn sabab` yoki `/ban sabab` yuborish ham mumkin. Aniq target argumenti berilsa ID, tanilgan `@username` yoki profil havolasi ishlatiladi.

Ogohlantirishlar guruhlar bo‘yicha alohida sanaladi va diskka saqlanadi. Botga guruhda administrator va foydalanuvchilarni bloklash (`can_restrict_members`) huquqi kerak. Bot, `.env` adminlari va doimiy guruh adminlari bu buyruqlar bilan cheklanmaydi. Savdo uchun botning o‘zi vaqtincha admin qilgan qatnashchidan avval vaqtinchalik adminlik olinadi, keyin bloklanadi. Uning faol savdosi avtomatik yopilmaydi; admin savdo holati haqida ogohlantiriladi. Bloklash bajarilmasa, hisoblagich saqlanadi va huquqlarni tiklab `/ban USER_ID` bilan qayta urinish mumkin. Buyruqlar oddiy foydalanuvchi, boshqa guruh admini yoki anonim guruh nomidan yuborilsa bot jim qoladi.

Admin sozlamalarida `👥 Ruxsat berilgan guruhlar` ostida `📜 Savdolar tarixi` bor. Avval boshlanish sanasini, keyin oxirgi sanani `DD.MM.YYYY` shaklida kiriting (`YYYY-MM-DD` ham qabul qilinadi). Oxirgi kun to‘liq hisobga olinadi; tanlash savdo boshlangan sana va Toshkent vaqti bo‘yicha bajariladi. Hisobot barcha saqlangan guruhlardagi savdolarni, jumladan faol, yakunlangan va bekor qilingan savdolarni qamrab oladi. Hali qatnashchilari yig‘ilmagan takliflar savdolar ro‘yxatiga kirmaydi.

Har bir savdoda raqam, holat, guruh, oluvchi va sotuvchining profil havolalari, har birining bergan yulduzli bahosi, boshlanish va tugash vaqti, savdo summasi, xizmat haqi va jami ko‘rsatiladi. To‘lov tasdiqlangan vaqt bo‘lsa u ham chiqadi. Bir sahifada uchta savdo, pastida oldingi/keyingi tugmalari bor. Umumiy statistika yakunlangan savdolar bo‘yicha hisoblanadi; bekor qilingan va faol savdolar daromadga qo‘shilmaydi. Bu hisob haqiqiy bank tushumining tekshiruvi emas, saqlangan savdo yozuvlaridan tuziladi. Eski yozuvlarda saqlanmagan vaqt va summalar o‘rniga `Saqlanmagan`, baho bo‘lmasa `Baholanmagan` chiqadi. Yangi yakunlangan yoki bekor qilingan savdoning tugash vaqti va buyruqni bajargan admin IDsi saqlanadi. Qidiruv faqat `.env`dagi adminlar uchun; sahifalash tugmalari qidiruvni ochgan adminga tegishli va bir soat amal qiladi. Restartdan keyin sanalarni qayta tanlang.

Yagona boshqaruv ruxsati `.env`dagi `ADMINS` ro‘yxatidir. Telegram guruhidagi `creator`, `administrator` maqomi yoki `can_promote_members` huquqi botni boshqarishga ruxsat bermaydi. `.env`dagi admin guruhda oddiy a’zo bo‘lsa ham `/boshlash ...`, `/tushdi`, `/tugatish`, `/tushmadi`, `/holat` va guruhdagi `/yordam` buyruqlarini ishlata oladi. Anonim guruh nomidan yuborilgan buyruqning haqiqiy egasini tekshirib bo‘lmagani uchun admin buyruqlarini shaxsiy profilingiz nomidan yuboring.

Botning o‘z Telegram huquqlari alohida tekshiriladi. Qatnashchiga vaqtinchalik adminlik berish va uni qaytarib olish uchun bot guruhda admin va `can_promote_members` huquqiga ega bo‘lishi kerak. Bot huquqi yetishmasa, xabar aynan botning huquqiga tegishli bo‘ladi. `.env`dagi adminning Telegram admini emasligi sabab boshqaruv rad etilmaydi.

Savdo qatnashchisi avvaldan guruh administratori yoki egasi bo‘lsa, uning huquq va unvoni o‘zgartirilmaydi. Savdo uchun yangi berilgan vaqtinchalik adminliklar alohida saqlanadi va yakunda faqat ular olinadi. Olib tashlashda xato bo‘lsa, yozuv saqlanadi va admin `/tugatish` orqali qayta urinishi mumkin. Bu ma’lumot restartdan keyin ham saqlanadi.

Slash buyruqlar uchun umumiy middleware barcha yangi va eski aliaslarni, bot username qo‘shilgan shakllarni hamda noma’lum buyruqlarni handlerdan oldin tekshiradi. Telegram guruhidagi admin yoki egasi bo‘lish bu tekshiruvdan ozod qilmaydi. `/boshlash`, `/yordam`, `/bekor` shaxsiy chatda ham faqat `.env` adminlar uchun. Oddiy foydalanuvchi savdo yaratish, rol tanlash va o‘z taklifini bekor qilishni tugmalar orqali bajaradi.

Ruxsatsiz buyruqqa bot shaxsiy chatda ham, guruhda ham hech qanday javob bermaydi. Anonim yoki yuboruvchisi aniqlanmagan buyruqlar ham jim e’tiborsiz qoldiriladi. Shaxsiy `/start` va taklif havolalari foydalanuvchining botga kirishi uchun saqlangan; ular admin boshqaruv huquqlarini bermaydi.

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
