# Savdo bot loyihasi tekshiruvi

Sana: 2026-12-24. Qamrov: main.py, requirements.txt, QOLLANMA.md, mise.toml, .python-version, .gitignore va .env sozlamalarining mavjudligi. Maxfiy qiymatlar hisobotga kiritilmadi. Ilova kodi o‘zgartirilmadi.

## Yuqori ustuvorlikdagi muammolar

### 1. Bir savdoni parallel boshlash mumkin

Manzil: main.py:494–550.

Roziliklar to‘plami yangilangandan so‘ng Telegram so‘rovlarida `await` bor, lekin savdo uchun qulf yoki alohida boshlanmoqda holati yo‘q. Ikkala callback bir vaqtda kelganda ikkalasi ham ikki rozilikni ko‘rib, `grant_permissions`ni chaqiradi. Natijada adminlik berish va to‘lov xabarlari takrorlanishi, `del pending_deals[deal_key]` xato berishi mumkin. Timeout va bekor qilish ham shu jarayon bilan to‘qnashishi mumkin.

Tekshiruv: haqiqiy handler AST orqali ajratilib, Telegram chaqiruvlari maketlar bilan almashtirildi. Ikki callback `asyncio.gather` bilan bajarilganda adminlik berish 2 marta chaqirildi; kutilgan natija 1 marta edi.

Tavsiya: har savdo uchun `asyncio.Lock`, qulf ichida holatni qayta tekshirish, adminlik berishdan oldin saqlanadigan oraliq holat. Cancel, end va timeout ham shu qulfdan foydalansin.

### 2. Avvaldan mavjud administrator huquqlari saqlanmaydi

Manzil: main.py:342–387, 404–445.

Savdo qatnashchisining dastlabki admin maqomi va huquqlari yozib olinmaydi. Bot o‘zgartira oladigan mavjud admin qatnashsa, `promote_trade_user` uning huquqlarini False qiymatlariga almashtiradi; savdo yopilganda `demote_trade_user` uni butunlay oddiy a’zoga tushiradi. Promote yoki unvon berishda xato bo‘lsa ham demote bajariladi. Bu guruhning doimiy administratorlariga zarar yetkazishi mumkin.

Tavsiya: mavjud adminlarni savdo uchun o‘zgartirishni rad etish yoki boshlang‘ich huquq va unvonni saqlab, yakunda aynan tiklash. Faqat bot ushbu savdo uchun bergan huquqlarni qaytarib olish.

### 3. Adminlik berish xatosidan keyin savdo yopilmaydi

Manzil: main.py:418–422, 544–550, 683–705, 776–777, 882–883.

Adminlik berish muvaffaqiyatsiz bo‘lsa, holat `Adminlikda xatolik` bo‘ladi va pending yozuvi o‘chiriladi. Lekin `/end` va `/cancel` ushbu holatni qabul qilmaydi. Timeout ham faqat pending savdoni yopadi. Bu holat terminal hisoblanmagani sabab ikkala qatnashchi keyingi savdolardan bloklanadi. Rollback paytidagi demote natijasi ham tekshirilmaydi: adminlik qolib ketishi mumkin.

Tavsiya: bu holat uchun qayta urinish va bekor qilish yo‘lini qo‘shish; rollback natijasini saqlash; yechilmagan huquqlarni alohida ko‘rsatish.

### 4. Telegramdagi xato holatni diskka yozishga to‘sqinlik qiladi

Manzil: main.py:497–550, 712–733.

Rozilik diskka yoziladi, ammo adminlik muvaffaqiyatli berilgach yangi status faqat keyingi Telegram xabarlaridan so‘ng saqlanadi. Shu orada edit yoki send xato bersa, diskda ikki rozilikli pending savdo qolishi mumkin. Restartdan keyin qatnashchilar qayta rozilik bera olmaydi, timeout esa vaqtinchalik adminlarni olib tashlamasdan savdoni bekor qiladi. Yangi savdo yaratilganda dastlabki xabar yuborilmasa, timer yaratilmaydi va xotiradagi yozuv tozalanmaydi.

Tavsiya: muhim o‘tishlarni tashqi xabarlardan oldin saqlash, xabarlarni qayta yuborishni holat o‘tishidan ajratish va startupda oraliq holatlarni tiklash.

## O‘rta ustuvorlikdagi muammolar

### 5. Faol savdo bor guruhdan bot chiqib ketishi mumkin

Manzil: main.py:1050–1057.

Admin paneldagi chiqish buyrug‘i faol savdolar yoki vaqtinchalik administratorlarni tekshirmaydi. Bot chiqib ketgandan so‘ng adminlikni qaytarib ololmaydi; savdo yozuvlari qolib, qatnashchilar boshqa savdolardan ham bloklanadi.

Tavsiya: yechilmagan savdolar mavjud bo‘lsa chiqishni to‘xtatish va ularni yopish yo‘lini ko‘rsatish.

### 6. Holat fayli buzilganda ishlash davom etadi

Manzil: main.py:115–157, 159–190.

Yuklash bosqichma-bosqich global lug‘atlarni o‘zgartiradi. Bitta noto‘g‘ri yozuv umumiy xatoga olib kelganda bot qisman yoki bo‘sh holat bilan ishlashni davom ettiradi. Keyingi `save_state` mavjud faylni shu to‘liq bo‘lmagan ma’lumot bilan almashtirishi mumkin. Saqlash xatosi ham faqat logga yoziladi; foydalanuvchiga amal muvaffaqiyatli ko‘rinishi mumkin.

Tavsiya: faylni vaqtinchalik modelga to‘liq yuklab tekshirgandan keyin global holatga o‘tkazish; buzilgan faylni saqlab qolish; saqlash xatolarini chaqiruvchiga yetkazish. Muhim savdolar uchun tranzaksiyali saqlash mosroq.

### 7. Shaxsiy chatdagi /start foydalanuvchini ro‘yxatga olmaydi

Manzil: main.py:599–605, 665–666, 1098–1107.

Ogohlantirish foydalanuvchiga botga `/start` bosishni aytadi, ammo private `/start` `remember_user`ni chaqirmaydi. Umumiy cache handler ham private chatni tashlab ketadi. Shuning uchun bu ko‘rsatmani bajargan foydalanuvchining @username orqali topilishi ta’minlanmaydi. `/help` tavsiyasi ham private chatda guruh admin huquqini tekshiradigan handlerga olib boradi.

Tavsiya: private `/start`da foydalanuvchini ro‘yxatga olish va guruhga xos qidiruv bilan qanday bog‘lanishini aniq belgilash; oddiy foydalanuvchiga mos yordam matni berish.

### 8. To‘lov rekvizitlari yashirilganda eski to‘lash ko‘rsatmasi qoladi

Manzil: main.py:32–58, 809–813, 850–854, 899–901.

Confirm, end yoki cancel rekvizitlarni yashiradi, lekin tahrirlangan xabar baribir `TO‘LOVDA` deb nomlanadi va pul o‘tkazishni so‘raydi. Savdo allaqachon tasdiqlangan yoki bekor qilingan bo‘lsa ham foydalanuvchi noto‘g‘ri ko‘rsatma oladi. Edit xatosi esa faqat logda qoladi va rekvizitlar ochiq qolishi mumkin.

Tavsiya: joriy holatga mos yakuniy matn; edit xatosini admin uchun ko‘rsatish va qayta urinish imkoniyati.

### 9. Chek tasdig‘ining xabar IDsi restartda yo‘qoladi

Manzil: main.py:131–143, 164–181, 853.

`confirmed_receipt_message_id` xotiraga yoziladi, ammo save/load sxemasida yo‘q. Restartdan keyin tasdiqlangan chek bilan bog‘lanish yo‘qoladi.

Tavsiya: maydonni saqlash va yuklashga qo‘shish; tasdiqlagan admin IDsi va vaqtini ham qayd etish.

### 10. Holat va guruhlar ro‘yxati sahifalanmagan

Manzil: main.py:976–987, 1064–1096.

`/status` barcha ochiq savdolarni bitta Telegram xabariga, guruhlar paneli esa barcha guruhlarni bitta klaviaturaga joylaydi. Ma’lumot ko‘payganda Telegram chegaralari sabab so‘rov ishlamay qolishi mumkin. Terminal savdolar ham doimiy saqlanadi va har saqlashda qayta yoziladi.

Tavsiya: sahifalash, xabarlarni bo‘lish va tarixni arxivlash.

## Tekshiruv natijalari va chegaralari

- `main.py` Python AST sintaksis tekshiruvidan o‘tdi.
- `requirements.txt` paketlari alohida uv muhitida Python 3.12.12 bilan o‘rnatildi. aiogram 3.4.1 importi va `DefaultBotProperties` bilan sinov Bot obyektini yaratish muvaffaqiyatli bo‘ldi.
- Parallel rozilik muammosi haqiqiy handler kodi va soxta Telegram obyektlari bilan takrorlandi.
- `.env` va holat fayli `.gitignore`da bor; `git ls-files` natijasida ular kuzatilmaydi. Gitda generatsiya qilingan `__pycache__/main.cpython-314.pyc` bor; uni kuzatuvdan chiqarish va `__pycache__/`ni ignore qilish kerak.
- Repo ichida avtomatlashtirilgan test to‘plami topilmadi.
- `.python-version` 3.12.8 ni belgilaydi. Ushbu kompyuterdagi oddiy `python` buyrug‘i ishlamadi; tekshiruv uv orqali mavjud 3.12.12 da bajarildi. Aynan 3.12.8 muhiti tekshirilmadi.
- Haqiqiy token orqali Telegramga ulanilmadi, to‘lovlar va guruh administratorlari o‘zgartirilmadi. Polling, guruh huquqlari, haqiqiy callback yetkazilishi va restartdan keyingi Telegram integratsiyasi yakuniy sinovdan o‘tkazilmadi.
- Bog‘liqliklarning xavfsizlik zaifliklari bazalari bo‘yicha tekshiruv o‘tkazilmadi; paketlarning o‘rnatilishi ularning xavfsizligini tasdiqlamaydi.

Loyihani 100% xatosiz deb tasdiqlashga asos yo‘q. Avvalo 1–4-bandlarni tuzatish, keyin alohida sinov guruhida parallel callback, API xatosi, bekor qilish va restart ssenariylarini tekshirish kerak.
