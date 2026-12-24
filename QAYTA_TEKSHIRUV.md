# Shaxsiy chatdagi savdo jarayoni: qayta tekshiruv

Tekshiruv paytidagi main.py kodi va tests/test_admin_access.py asosida tayyorlandi. Haqiqiy Telegramga ulanilmadi, .env qiymatlari va haqiqiy savdo holati o‘zgartirilmadi. Ilova kodiga tuzatish kiritilmadi.

Mavjud 46 ta avtomatik test o‘tdi. Qo‘shimcha ravishda Telegram so‘rovlarini maket bilan almashtirib, quyidagi olti holat takrorlandi. Testlarning o‘tishi ushbu xato holatlari ham qamrab olinganini anglatmaydi.

## Tasdiqlangan muammolar

### 1. Doimiy administrator huquqlari yo‘qolishi mumkin — yuqori ustuvorlik

Manzil: main.py:411, main.py:440, main.py:473, main.py:494.

Qatnashchining savdodan oldingi admin huquqlari saqlanmaydi. Adminlik berishda huquqlar False qiymatlariga almashtiriladi, cancel/end esa ikkala qatnashchini ham demote qiladi. Bot o‘zgartira oladigan doimiy admin shu sabab huquqlaridan ayrilishi mumkin. Promote xatosidan keyingi rollback ham dastlabki maqomni hisobga olmaydi.

Maketdagi tekshiruv: 22-IDli qatnashchi dastlab administrator qilib belgilandi. Savdo tasdiqlanib, bekor qilinganda unga huquqlarni o‘zgartirish va demote so‘rovlari yuborildi. Haqiqiy Telegram bu so‘rovlarni qabul qilishi botning ushbu administratorni o‘zgartirish huquqiga bog‘liq.

Tuzatish: doimiy adminlarni o‘zgartirmaslik yoki boshlang‘ich huquq/unvonni saqlab tiklash. Har savdo uchun aynan kimga vaqtinchalik adminlik berilganini qayd etish.

### 2. Telegram callback javobidagi xato savdoni osiltiradi — yuqori ustuvorlik

Manzil: main.py:637–659.

Ikkinchi rozilik diskka yozilgach, `call.answer` chaqiriladi; shundan keyingina savdo faollashtiriladi. `call.answer` xato bersa, faollashtirish bajarilmaydi. Qayta bosilganda ikkala qatnashchiga ham avval rozilik bergani aytiladi va jarayon davom etmaydi.

Maketdagi natija: 2 ta rozilik, holat hali pending, adminlik berish chaqiruvlari 0 ta. Ikkala tugmani qayta bosish ham savdoni boshlamadi.

Tuzatish: callback bildirishnomasidagi xato holat o‘tishini to‘xtatmasin. Ikki rozilikli pending savdoni qayta ishlash imkoniyati bo‘lsin.

### 3. Juda katta summa kiritilsa suhbat xato bilan to‘xtaydi — o‘rta ustuvorlik

Manzil: main.py:77, main.py:87, main.py:835, main.py:955–961.

Narx uzunligi yoki yuqori chegarasi tekshirilmaydi. 40 xonali son kiritilganda `parse_price` uni qabul qildi, lekin xizmat haqi hisobida `decimal.InvalidOperation` yuz berdi. Shakl bu paytda review bosqichiga o‘tib bo‘lgan; keyingi ko‘rsatishlar ham shu hisoblashda xato berishi mumkin.

Tuzatish: xizmat talabiga mos maksimal summa belgilash, komissiyani hisoblab tekshirgandan keyingina bosqichni almashtirish va foydalanuvchiga tushunarli xato berish.

Qo‘shimcha UX holati: chiqishda ko‘rsatiladigan `100 000` summasi hozir kirishda qabul qilinmaydi. `100000` va `100.000` ishlaydi. Nusxa ko‘chirib qayta kiritishni qulay qilish uchun bo‘shliq bilan yozilishini ham qo‘llash mumkin.

### 4. Shaxsiy /cancel ochilgan savdoni bekor qilmaydi, lekin javob chalg‘itadi — o‘rta ustuvorlik

Manzil: main.py:864–879, main.py:1386.

Shaxsiy chatdagi `/cancel` faqat to‘ldirilayotgan shaklni tozalaydi va «Savdo ochish bekor qilindi» deb javob beradi. Guruhga allaqachon yuborilgan savdo esa pending bo‘lib qoladi. Bu koddagi vazifalar ajratilishiga mos, ammo foydalanuvchi uchun aniq emas.

Maketdagi tekshiruv: ochilgan savdodan keyin shaxsiy `/cancel` yuborildi; javob bekor qilish haqida bo‘ldi, savdo holati o‘zgarmadi.

Natijada sherik rozilik bermagan taklifda 10 daqiqagacha boshqa savdoga kira olmaydi. Hozir sherik uchun «Rad etaman» tugmasi yo‘q; guruhdagi bekor qilish adminlar bilan cheklangan.

Tuzatish: shakl yo‘q bo‘lsa aynan shuni aytish; ochiq taklifni «Mening savdolarim» orqali ko‘rsatish; pending bosqichida qatnashchilarga rad etish/bekor qilish yo‘lini berish. To‘lovdan keyingi bekor qilish qoidasi alohida qolsin.

### 5. Bekor qilingan savdoning xabari hamon pul to‘lashni so‘raydi — o‘rta ustuvorlik

Manzil: main.py:35–60, main.py:1368, main.py:1416.

To‘lov xabari yashirilganda karta raqamlari o‘rniga belgilar qo‘yiladi, lekin sarlavha TO‘LOVDA bo‘lib qoladi va pul o‘tkazish ko‘rsatmasi saqlanadi. Bu confirm/end/cancel uchun bir xil funksiya.

Maketdagi tekshiruv: savdo bekor qilinganidan keyingi edit xabari ham 110 000 so‘m to‘lash ko‘rsatmasini saqladi.

Tuzatish: xabar sarlavhasi va matnini haqiqiy holatga mos almashtirish. To‘lov tasdiqlangach yoki savdo bekor qilingach qayta to‘lash ko‘rsatmasi chiqmasin.

### 6. Tasdiqlangan chek bilan bog‘lanish restartda yo‘qoladi — o‘rta ustuvorlik

Manzil: main.py:162–245, main.py:1370.

`confirmed_receipt_message_id` xotiraga yoziladi, lekin saqlash/yuklash sxemasiga kiritilmagan. Maydon qo‘shilib, holat qayta yuklanganda yo‘qoldi.

Tuzatish: chek xabar IDsi, tasdiqlagan admin va tasdiqlangan vaqtni doimiy saqlash.

## Koddan ko‘ringan qo‘shimcha xavflar

- JSON yuklash xatosi faqat logga yoziladi; qisman yuklangan ma’lumot bilan keyingi saqlash eski holatni yo‘qotishi mumkin. Zaxira va to‘liq validatsiya kerak. Ayrim chaqiruvlar `save_state`ning False natijasini tekshirmaydi.
- To‘lov kartalari bo‘sh bo‘lsa ham savdo to‘lov bosqichiga o‘tadi. Sozlamada karta yo‘qligini ishga tushishda yoki savdo ochishda aniqlash kerak.
- Guruhlar ro‘yxati botning ayni paytdagi adminlik huquqini oldindan tekshirmaydi. Foydalanuvchi shaklni tugatgandan keyin bot huquqi yetishmasligi aniqlanishi mumkin.
- Guruh o‘ta band bo‘lsa, bitta guruh uchun umumiy qulf ortida tugma javoblari kechikishi mumkin; ayniqsa adminlarga birma-bir xabar yuborilayotganda.
- Savdolar holati bitta katta xabar, guruhlar esa bitta katta klaviatura sifatida chiqariladi. Hajm oshganda bo‘lib ko‘rsatish kerak.
- Guruh oddiy group turidan supergroupga o‘tsa, ruxsat va savdo IDlarini yangi chat IDga ko‘chirish uchun alohida migratsiya ishlovi yo‘q.

Bu qo‘shimcha bandlar ushbu tekshiruvda real Telegramda takrorlanmadi.

## Dizaynni yaxshilash takliflari

### Bosh menyu

Oddiy foydalanuvchi:

```text
🛍 Savdo boshlash
📋 Mening savdolarim   ❓ Yordam
```

Global admin uchun shu menyuga `⚙️ Admin sozlamalari` qo‘shiladi.

### Bosqichlar

Har xabarda joylashuv aniq ko‘rinsin: «1/4 · Sherik», «2/4 · Sizning rolingiz», «3/4 · Summa», «4/4 · Tekshirish». Guruh tanlash kerak bo‘lsa u alohida birinchi ekran bo‘lsin. Xatoda qaysi qiymat noto‘g‘ri ekanini aytish kerak: o‘zini sherik qilish, guruhga qo‘shilmaganlik, bot akkaunti yoki topilmagan username hozir bir xil umumiy javobga aylanadi.

### Yakuniy tekshirish kartasi

```text
SAVDO MA’LUMOTLARI

Guruh: Savdo guruhi
Sotuvchi: Ali
Oluvchi: Vali

Narx:          100 000 so‘m
Xizmat haqi:    10 000 so‘m (10%)
Jami to‘lov:   110 000 so‘m

✅ Guruhga yuborish
✏️ Summani o‘zgartirish
🔄 Rollarni almashtirish
⬅️ Orqaga       ❌ Bekor qilish
```

Bu yerda «Guruhga yuborish» hozirgi «Savdoni boshlash»dan aniqroq: oddiy foydalanuvchida savdo hali ikkala tomon roziligini kutadi. Komissiya foizi haqiqiy sozlamadan ko‘rsatilsin.

### Rozilik va savdo holati

- Sotuvchi va oluvchining tasdig‘i alohida ko‘rinsin: «Sotuvchi ✅ / Oluvchi ⏳».
- Guruhdagi xabarda «🤝 Roziman» va «❌ Rad etaman» bo‘lsin; faqat savdo qatnashchilari foydalana olsin.
- Yuborilgach shaxsiy chatda «👥 Savdo xabariga o‘tish» tugmasi bo‘lsin. Yopiq guruh uchun foydalanuvchi a’zoligi va mavjud xabar havolasi hisobga olinsin.
- Savdo holati bitta asosiy kartada yangilansin. Takroriy katta sarlavha va uzun chiziqlar kamaytirilsin; muhim summa va keyingi harakat ajralib tursin.
- Yakunlangan savdoni «YAKUNLANDI» deb ko‘rsatish kerak; hozirgi «YAKUNLASHDA» matni ichki terminal holatga mos emas.

Tavsiya etilgan navbat: avval 1–2-muammolar; keyin summa va xabar holatlari; undan keyin «Mening savdolarim», rad etish va savdo xabariga o‘tish bilan dizaynni yangilash.
