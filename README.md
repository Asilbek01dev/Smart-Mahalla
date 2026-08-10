# 🤖 Qoraqalpoğiston Mahalla Xodimlari Bot - O'rnatish Ko'rsatmasi

## 📋 Kerakli Kutubxonalar

```bash
pip install python-telegram-bot==20.7
```

## ⚙️ Python 3.12 da Sozlash

```python
import sys
import asyncio

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
```

## 🚀 Botni Ishga Tushirish

### 1. Admin ID ni sozlash (MUHIM!)

main.py da quyidagi qismini toping:
```python
ADMIN_IDS = [
    123456789,  # O'zingizning Telegram ID sini kiriting
    987654321   # Boshqa adminlar bo'lsa qo'shing
]
```

**Telegram ID sini topish:**
- [@userinfobot](https://t.me/userinfobot) botga /start yuboring
- Sizning ID raqamingizni ko'rasiz
- Shu raqamni `ADMIN_IDS` ga kiriting

### 2. Bot Token ni sozlash

main.py da:
```python
TOKEN = os.getenv('BOT_TOKEN', 'SIZNING_TOKENINGIZ')
```

### 3. Botni ishga tushirish

```bash
python main.py
```

## 👨‍💼 ADMIN PANELI

### Admin Funksiyalari

`/admin` buyrug'ini yuboring

### 1️⃣ Mahallalarni Boshqarish

**Funksiyalari:**
- ✅ Tumanlarni ko'rish (17 ta)
- ✅ Mahallalar ro'yxati (xodim soni bilan)
- ✅ Mahallani o'chirish (tasdiqlash bilan)

**Mahallani o'chirish jarayoni:**
```
1. 🗑️ O'chirish tugmasini bosing
2. ⚠️ "Haqiqatdan ham o'chirisizmi?" so'rovi
3. ✅ Tasdiqlang
4. 🗑️ Mahalla va barcha xodimlari o'chirib tashlanadi
```

### 2️⃣ Xodimlari Tahrirlash

**Tahrirlash imkoniyatlari:**
- 👤 **F.I.O. tahrirlash** - Ism-familyani o'zgartirish
- 📞 **Telefon tahrirlash** - Telefon raqamini o'zgartirish

**Tahrirlash jarayoni:**
```
1. Mahallani tanlang
2. Xodimni tanlang
3. 👤 F.I.O. tahrirla yoki 📞 Telefon tahrirla
4. Yangi ma'lumotni yozing
5. ✅ Database ga avtomatik saqlanadi
```

## 📊 Mahallalar Ro'yxati (Admin Panelida)

Quyidagicha ko'rsatiladi:

```
👥 Botanika MFY: 7 ta xodim        [📝] [🗑️]
👥 Hawa joli MFY: 5 ta xodim        [📝] [🗑️]
👥 Aydin jol MFY: 6 ta xodim        [📝] [🗑️]
```

Har bir mahallaning yonida:
- **📝 Tahrirlash** - Xodimlari tahrirlash
- **🗑️ O'chirish** - Mahallani o'chirish

## 📁 Fayl Strukturasi

```
SmartMahalla/
├── main.py                          # Bot asosiy fayli
├── qoraqalpogiston_mahalla.db       # SQLite ma'lumotlar bazasi
├── pending_actions.json             # Navbatdagi amallar
└── README.md                        # Bu fayl
```

## ✅ Tekshiruv

Bot ishga tushganda:

```
🔧 Ma'lumotlar bazasi sozlanmoqda...
✅ Namuna mahallalar bazaga qo'shildi
🔄 Bot ishga tushirilmoqda...
✅ Qoraqalpoğiston mahalla xodimlari boti tayyor!
📱 /start buyrug'ini yuboring.
👨‍💼 Admin paneli: /admin
```

## 📱 Bot Buyruqlari

### Barcha Userlar:
- `/start` - Botni boshlash
- Mahallalar ma'lumoti
- Statistika
- Yangiliklar

### Faqat Adminlar:
- `/admin` - Admin paneliga kirish

## 🔒 Xavfsizlik

1. **Admin ID sini xavfsiz joyda saqlang!**
2. `.env` faylini `.gitignore` ga qo'shing
3. Token ni hech kimga bermang

## 🐛 Xatolarni Hal Qilish

### `RuntimeError: There is no current event loop`
- Windows da `asyncio.WindowsSelectorEventLoopPolicy()` ishlatiladi (kod boshida)

### `ModuleNotFoundError: No module named 'telegram'`
```bash
pip install python-telegram-bot==20.7
```

### Admin paneli ko'rsatilmayotgan bo'lsa:
1. Telegram ID ni `ADMIN_IDS` da tekshiring
2. Bot ni qayta ishga tushiring
3. `/admin` buyrug'ini yuborish

## 📊 Database Jadvallar

### tumanlar
```
tuman_id | tuman_nomi | tuman_kodi
```

### mahallalar
```
mahalla_id | mahalla_nomi | tuman_id | sektor
```

### xodimlar
```
xodim_id | mahalla_id | position | full_name | phone
```

### foydalanuvchilar
```
user_id | full_name | username | phone | first_seen | last_seen
```

## 🎯 Keyingi Qadamlar

1. **Mahallalar ma'lumotlarini to'ldirib chiqing**
2. **Xodimlari tahrirlash funksiyasini ishlating**
3. **NDTU Test Bot linki sini o'zgartiring**
4. **Production server ga deploy qiling**

---

## 🖥️ Billur VPS'ga joylash (Ubuntu Server 22 LTS)

> **MUHIM:** Loyihada 3 ta bot fayli bor edi: `main.py`, `sinov2.py`,
> `sinov4.py`. Tekshiruv asosida **`main.py`** — haqiqiy, 145 ta faol
> foydalanuvchisi bo'lgan production bot ekanligi tasdiqlandi (baza:
> `qoraqalpogiston_mahalla.db`, 17 tuman). `sinov2.py`/`sinov4.py` va
> ularning bazasi (`mahalla_bot.db`, butun O'zbekiston bo'yicha, 170
> tuman) — hali sinov bosqichida (atigi 1 foydalanuvchi), ular ham
> saqlab qolindi, lekin serverga **joylanmaydi**.

### 1. Loyihani serverga yuklash

```bash
scp -r Smart_mahalla user@billur-server-ip:~/
ssh user@billur-server-ip
cd ~/Smart_mahalla
```

### 2. Python muhitini tayyorlash

```bash
python3 --version          # Ubuntu 22 LTS'da odatda 3.10 bor, yetarli
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Tokenni xavfsiz joyga o'tkazish

```bash
cp .env.example .env
nano .env       # BOT_TOKEN qiymatini tekshiring/yangilang
```

### 4. Qo'lda sinab ko'rish

```bash
python3 main.py
```

Botga Telegram'da `/start` yozib tekshiring, `Ctrl+C` bilan to'xtating.

### 5. 24/7 ishlashi uchun systemd xizmatiga o'rnatish

```bash
sudo cp mahalla-bot.service.example /etc/systemd/system/mahalla-bot.service
sudo nano /etc/systemd/system/mahalla-bot.service   # YOUR_SERVER_USERNAME'ni almashtiring
sudo systemctl daemon-reload
sudo systemctl enable mahalla-bot
sudo systemctl start mahalla-bot

# Holatini tekshirish:
sudo systemctl status mahalla-bot

# Loglarni ko'rish:
sudo journalctl -u mahalla-bot -f
```

Endi server qayta yuklansa ham bot avtomatik ishga tushadi.

### 6. Ma'lumotlar xavfsizligi haqida

- `qoraqalpogiston_mahalla.db` va `pending_actions.json` — bular sizning
  **haqiqiy ishlab turgan ma'lumotlaringiz** (145 foydalanuvchi, 3066
  xodim, 39 kutilayotgan amal). Ular fayl nomlari o'zgartirilmagan holda,
  `main.py` bilan **bir xil papkada** turishi shart (kod ularga nisbiy
  yo'l — `'qoraqalpogiston_mahalla.db'` — orqali murojaat qiladi).
- Serverga birinchi marta yuklashdan oldin, ehtiyot chorasi sifatida bu
  ikkala faylning zaxira nusxasini kompyuteringizda alohida saqlab qo'ying:
  ```bash
  cp qoraqalpogiston_mahalla.db qoraqalpogiston_mahalla.db.backup
  cp pending_actions.json pending_actions.json.backup
  ```
- `init_db()` funksiyasi faqat `CREATE TABLE IF NOT EXISTS` ishlatadi —
  ya'ni botni qayta ishga tushirish mavjud ma'lumotlarni **hech qachon**
  o'chirmaydi.

### 7. Procfile.txt va runtime.txt haqida

Bu fayllar Heroku kabi platformalar uchun mo'ljallangan edi (avtomatik
deploy konfiguratsiyasi). Oddiy VPS'da (Billur) ular **kerak emas**,
lekin zararli ham emas — shuning uchun ular ham loyihada saqlab qolindi,
shunchaki e'tiborsiz qoldirishingiz mumkin.

---

**Savollaringiz bo'lsa, admin panelida tekshiring! 🚀**
