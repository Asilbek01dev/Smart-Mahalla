"""
O'zbekiston Mahalla Xodimlari Boti
python-telegram-bot == 22.6
"""

import sys
import asyncio
import os
import sqlite3
import logging

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ============================================================
#  ⚙️  SOZLAMALAR
# ============================================================
TOKEN     = os.getenv("BOT_TOKEN", "8531389516:AAEY0G87U6HuoJ7OIwrohctgCDj8eUQOn2A")
ADMIN_IDS: list[int] = [5541062534]
DB_PATH   = "mahalla_bot.db"

# Tashqi bot havolalari
QORAQALPOGISTON_URL  = "https://t.me/SmartMahallaQRbot?start=_tgr_dJVhzy01NTFi"
UZBEKISTON_BOT_URL   = "https://t.me/Stikerch_bot"

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ============================================================
#  🗄️  DATABASE
# ============================================================
def db_connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def setup_db() -> None:
    print(f"🔧 '{DB_PATH}' tekshirilmoqda...")
    conn = db_connect()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS viloyatlar (
            viloyat_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            viloyat_nomi TEXT NOT NULL UNIQUE,
            viloyat_kodi TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS tumanlar (
            tuman_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            tuman_nomi TEXT NOT NULL,
            tuman_kodi TEXT NOT NULL UNIQUE,
            viloyat_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS mahallalar (
            mahalla_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            mahalla_nomi TEXT NOT NULL,
            tuman_id     INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS xodimlar (
            xodim_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            mahalla_id INTEGER NOT NULL,
            position   TEXT NOT NULL,
            full_name  TEXT NOT NULL DEFAULT 'VAKANT',
            phone      TEXT NOT NULL DEFAULT '-'
        );
        CREATE TABLE IF NOT EXISTS foydalanuvchilar (
            user_id   INTEGER PRIMARY KEY,
            full_name TEXT,
            username  TEXT,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    conn.close()
    seed_data()
    print(f"✅ '{DB_PATH}' tayyor!")


# ============================================================
#  🌱  SEED DATA  (Qoraqalpog'iston YO'Q — tashqi bot)
# ============================================================
def seed_data() -> None:
    conn = db_connect()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM viloyatlar")
    if c.fetchone()[0] > 0:
        conn.close()
        print("ℹ️  Ma'lumotlar allaqachon mavjud — o'tkazib yuborildi")
        return

    print("➕ Ma'lumotlar qo'shilmoqda...")

    viloyatlar = [
        ("Toshkent shahri",      "toshkent_sh"),
        ("Toshkent viloyati",    "toshkent_v"),
        ("Samarqand viloyati",   "samarqand"),
        ("Buxoro viloyati",      "buxoro"),
        ("Andijon viloyati",     "andijon"),
        ("Farg'ona viloyati",    "fargona"),
        ("Namangan viloyati",    "namangan"),
        ("Qashqadaryo viloyati", "qashqadaryo"),
        ("Surxondaryo viloyati", "surxondaryo"),
        ("Jizzax viloyati",      "jizzax"),
        ("Sirdaryo viloyati",    "sirdaryo"),
        ("Navoiy viloyati",      "navoiy"),
        ("Xorazm viloyati",      "xorazm"),
    ]
    c.executemany(
        "INSERT OR IGNORE INTO viloyatlar (viloyat_nomi, viloyat_kodi) VALUES (?,?)",
        viloyatlar,
    )

    def vid(kodi: str) -> int:
        return c.execute(
            "SELECT viloyat_id FROM viloyatlar WHERE viloyat_kodi=?", (kodi,)
        ).fetchone()[0]

    def add_t(vkodi: str, lst: list) -> None:
        v = vid(vkodi)
        for nomi, kodi in lst:
            c.execute(
                "INSERT OR IGNORE INTO tumanlar (tuman_nomi, tuman_kodi, viloyat_id) VALUES (?,?,?)",
                (nomi, kodi, v),
            )

    def get_tid(tkodi: str):
        r = c.execute(
            "SELECT tuman_id FROM tumanlar WHERE tuman_kodi=?", (tkodi,)
        ).fetchone()
        return r[0] if r else None

    DEFAULT_POS = [
        "Mahalla raisi",
        "Profilaktika inspektori",
        "Hokim yordamchisi",
        "Xotin-qizlar faoli",
        "Yoshlar yetakchisi",
        "Ijtimoiy xodim",
        "Soliq xodimi",
    ]

    def add_m(tkodi: str, lst: list) -> None:
        t = get_tid(tkodi)
        if not t:
            return
        if c.execute(
            "SELECT COUNT(*) FROM mahallalar WHERE tuman_id=?", (t,)
        ).fetchone()[0] > 0:
            return
        for nomi in lst:
            c.execute(
                "INSERT INTO mahallalar (mahalla_nomi, tuman_id) VALUES (?,?)", (nomi, t)
            )
            mid = c.lastrowid
            for pos in DEFAULT_POS:
                c.execute(
                    "INSERT INTO xodimlar (mahalla_id, position, full_name, phone) VALUES (?,?,?,?)",
                    (mid, pos, "VAKANT", "-"),
                )

    # ── TOSHKENT SHAHRI ──────────────────────────────────────
    add_t("toshkent_sh", [
        ("Bektemir tumani",       "bektemir"),
        ("Chilonzor tumani",      "chilonzor"),
        ("Hamza tumani",          "hamza"),
        ("Mirobod tumani",        "mirobod"),
        ("Mirzo Ulug'bek tumani", "mirzo_ulugbek"),
        ("Olmazar tumani",        "olmazar"),
        ("Sergeli tumani",        "sergeli"),
        ("Shayxontohur tumani",   "shayxontohur"),
        ("Uchtepa tumani",        "uchtepa"),
        ("Yakkasaroy tumani",     "yakkasaroy"),
        ("Yashnobod tumani",      "yashnobod"),
        ("Yunusobod tumani",      "yunusobod"),
    ])
    add_m("bektemir",      ["Abay MFY", "Bektemir MYF","Gulbog' MFY",
    "Zabardas MFY",     "Zilola MFY",       "Iyqota   MFY",
    "Iqbol MFY",     "Majnuntol MFY",       "Mirishkor   MFY",
    "Musaffo MFY",     "Nurafshon MFY",       "Nurliyo'l   MFY",
    "Oltintopgan MFY",     "Rohat MFY",       "Sohil   MFY",
    "Ustozlar MFY",     "Xusayn Boyqaro MFY",       "Chashma   MFY"])
    add_m("chilonzor",     ["Chilonzor mahallasi",      "Olmazor mahallasi",      "Farrux mahallasi"])
    add_m("hamza",         ["Hamza mahallasi",          "Sharq mahallasi",        "Mustaqillik mahallasi"])
    add_m("mirobod",       ["Mirobod mahallasi",        "Markaziy mahallasi",     "Ipak yo'li mahallasi"])
    add_m("mirzo_ulugbek", ["Avayxon MFY", "Azamat MFY",  "Al Farobiy MFY",
                                    "Alisher Navoiy MFY", "Alisherobod MFY", "Alpomish MFY",
                                    "Asaka MFY", "Axillik MFY", "Axmad Yugnakiy MFY",
                                    "Bog'imaydon MFY", "Beshqapa MFY", "Bahor MFY",
                                    "Buyuk Ipak yo'li MFY", "Bo'z MFY", "Geologlar MFY",
                                    "Gulsanam MFY", "Gulzorobod MFY", "Geofizika MFY",
                                    "Darxon MFY", "Jasorat MFY", "Zakovat MFY",
                                    "Kamolot MFY", "Iqtidor MFY", "Ijodkor MFY",
                                    "Katta Oltintepa MFY", "Katta Yalong'osh ota MFY", "Katta Qorasuv MFY",
                                    "Minglola MFY", "Lashkarbegi MFY", "Ko'hna Mevazor MFY",
                                    "Mirzakalon Ismailiy MFY", "Munavvarqori MFY", "Mustqaillik MFY",
                                    "Nur MFY", "Nodirabegim MFY", "Navnihol MFY",
                                    "Oydin MFY", "Oliy Ximmat MFY", "Olimlar MFY",
                                    "Oqibat MFY", "Oltintep MFY", "Olmachi MFY",
                                    "Oqqo'rg'on MFY", "Pastkiyuz MFY", "Podshobog' MFY",
                                    "Sultoniya MFY", "Sarbon MFY", "Sayram MFY",
                                    "Temuriylar MFY", "Traktorsozlar MFY", "Turon MFY",
                                    "Feruza MFY", "Ulug'bek MFY", "Uyg'onish MFY",
                                    "Xabib Abdullaev MFY", "Xamid Olimjon MFY", "Humoyun MFY",
                                    "Shalola MFY", "Chingeldi MFY", "Chimyon MFY",
                                    "Shaxriobod MFY", "Shaxrisabz MFY", "Shukr Burxanov MFY",
                                    "Yuzrabot MFY", "Elobod MFY", "Sho'rtepa MFY",
                                    "Yalang'osh MFY", "Yangi Avayxon MFY", "Yangi Kamolot MFY","Yangi Olmachi MFY",""])
    add_m("olmazar",       ["Olmazar mahallasi",        "Bog'bon mahallasi",      "Qo'yliq mahallasi"])
    add_m("sergeli",       ["Sergeli mahallasi",        "Yangi shahar mahallasi", "Gulzor mahallasi"])
    add_m("shayxontohur",  ["Shayxontohur mahallasi",   "Ko'kcha mahallasi",      "Eski shahar mahallasi"])
    add_m("uchtepa",       ["Uchtepa mahallasi",        "Qorasaroy mahallasi",    "Yangi turmush mahallasi"])
    add_m("yakkasaroy",    ["Yakkasaroy mahallasi",     "Navruz mahallasi",       "Baxt mahallasi"])
    add_m("yashnobod",     ["Yashnobod mahallasi",      "Istiqlol mahallasi",     "Mehr-oqibat mahallasi"])
    add_m("yunusobod",     ["Yunusobod mahallasi",      "Do'stlik mahallasi",     "Tinchlik mahallasi"])

    # ── TOSHKENT VILOYATI ────────────────────────────────────
    add_t("toshkent_v", [
        ("Bekabad tumani",         "bekabad"),
        ("Bo'stonliq tumani",      "bostonliq"),
        ("Boka tumani",            "boka"),
        ("Chinoz tumani",          "chinoz"),
        ("Qibray tumani",          "qibray"),
        ("Oqqo'rg'on tumani",      "oqqorgon"),
        ("Ohangaron tumani",       "ohangaron"),
        ("Parkent tumani",         "parkent"),
        ("Piskent tumani",         "piskent"),
        ("Quyi Chirchiq tumani",   "quyi_chirchiq"),
        ("O'rta Chirchiq tumani",  "orta_chirchiq"),
        ("Yuqori Chirchiq tumani", "yuqori_chirchiq"),
        ("Yangiyo'l tumani",       "yangiyol"),
        ("Zangiota tumani",        "zangiota"),
        ("Toshkent tumani",        "toshkent_t"),
    ])
    add_m("bekabad",         ["Bekabad shahri mahallasi",  "Metallurg mahallasi",    "Sirdaryo bo'yi mahallasi"])
    add_m("bostonliq",       ["Bo'stonliq mahallasi",      "Chorvoq mahallasi",      "Tog' etagi mahallasi"])
    add_m("boka",            ["Boka mahallasi",            "Yangi Boka mahallasi",   "Gulbahor mahallasi"])
    add_m("chinoz",          ["Chinoz mahallasi",          "Sharq mahallasi",        "Navbahor mahallasi"])
    add_m("qibray",          ["Qibray mahallasi",          "Do'stlik mahallasi",     "Yangi Qibray mahallasi"])
    add_m("oqqorgon",        ["Oqqo'rg'on mahallasi",      "Mevazor mahallasi",      "Bog'iston mahallasi"])
    add_m("ohangaron",       ["Ohangaron mahallasi",       "Ko'mir mahallasi",       "Yangi hayot mahallasi"])
    add_m("parkent",         ["Parkent mahallasi",         "Bodomzor mahallasi",     "Sarchashma mahallasi"])
    add_m("piskent",         ["Piskent mahallasi",         "Qovunchi mahallasi",     "O'rikzor mahallasi"])
    add_m("quyi_chirchiq",   ["Quyi Chirchiq mahallasi",   "Paxtakor mahallasi",     "Yangiobod mahallasi"])
    add_m("orta_chirchiq",   ["O'rta Chirchiq mahallasi",  "Bog'cha mahallasi",      "Istiqlol mahallasi"])
    add_m("yuqori_chirchiq", ["Yuqori Chirchiq mahallasi", "Chorbog' mahallasi",     "Ariq bo'yi mahallasi"])
    add_m("yangiyol",        ["Yangiyo'l mahallasi",       "Saodat mahallasi",       "Ko'klam mahallasi"])
    add_m("zangiota",        ["Zangiota mahallasi",        "Imom Buxoriy mahallasi", "Yangi Zangiota mahallasi"])
    add_m("toshkent_t",      ["Toshkent tumani mahallasi", "Qoraqamish mahallasi",   "Zafar mahallasi"])

    # ── SAMARQAND VILOYATI ───────────────────────────────────
    add_t("samarqand", [
        ("Samarqand shahri",     "samarqand_sh"),
        ("Urgut tumani",         "urgut"),
        ("Bulung'ur tumani",     "bulungur"),
        ("Jomboy tumani",        "jomboy"),
        ("Kattaqo'rg'on tumani", "kattaqorgon"),
        ("Narpay tumani",        "narpay"),
        ("Nurobod tumani",       "nurobod"),
        ("Oqdaryo tumani",       "oqdaryo"),
        ("Pastdarg'om tumani",   "pastdargom"),
        ("Paxtachi tumani",      "paxtachi"),
        ("Payariq tumani",       "payariq"),
        ("Qo'shrabot tumani",    "qoshrabot"),
        ("Toyloq tumani",        "toyloq"),
        ("Ishtixon tumani",      "ishtixon"),
    ])
    add_m("samarqand_sh", ["Registon mahallasi",       "Siob mahallasi",              "Afrosiyob mahallasi"])
    add_m("urgut",        ["Urgut mahallasi",          "Bog'ishamol mahallasi",       "Sartepa mahallasi"])
    add_m("bulungur",     ["Bulung'ur mahallasi",      "Qo'rg'on mahallasi",          "Yangi Bulung'ur mahallasi"])
    add_m("jomboy",       ["Jomboy mahallasi",         "Zarafshon mahallasi",         "Guliston mahallasi"])
    add_m("kattaqorgon",  ["Kattaqo'rg'on mahallasi",  "Dehqon mahallasi",            "Navo mahallasi"])
    add_m("narpay",       ["Narpay mahallasi",         "Mehribon mahallasi",          "Baxt mahallasi"])
    add_m("nurobod",      ["Nurobod mahallasi",        "Nur mahallasi",               "Tog' mahallasi"])
    add_m("oqdaryo",      ["Oqdaryo mahallasi",        "Suv bo'yi mahallasi",         "Yangi obod mahallasi"])
    add_m("pastdargom",   ["Pastdarg'om mahallasi",    "Samarqand darvoza mahallasi", "Zafar mahallasi"])
    add_m("paxtachi",     ["Paxtachi mahallasi",       "Yangi Paxtachi mahallasi",    "Mehr mahallasi"])
    add_m("payariq",      ["Payariq mahallasi",        "Ko'kbuloq mahallasi",         "Obod mahallasi"])
    add_m("qoshrabot",    ["Qo'shrabot mahallasi",     "Tog' etagi mahallasi",        "Mustaqillik mahallasi"])
    add_m("toyloq",       ["Toyloq mahallasi",         "Yangi turmush mahallasi",     "Navro'z mahallasi"])
    add_m("ishtixon",     ["Ishtixon mahallasi",       "Gulsanam mahallasi",          "Xurmo mahallasi"])

    # ── BUXORO VILOYATI ──────────────────────────────────────
    add_t("buxoro", [
        ("Buxoro shahri",       "buxoro_sh"),
        ("Buxoro tumani",       "buxoro_t"),
        ("G'ijduvon tumani",    "gijduvon"),
        ("Jondor tumani",       "jondor"),
        ("Kogon tumani",        "kogon"),
        ("Olot tumani",         "olot"),
        ("Peshku tumani",       "peshku"),
        ("Qorovulbozor tumani", "qorovulbozor"),
        ("Romitan tumani",      "romitan"),
        ("Shofirkon tumani",    "shofirkon"),
        ("Vobkent tumani",      "vobkent"),
    ])
    add_m("buxoro_sh",    ["Ark mahallasi",           "Lab-i Hovuz mahallasi",     "Kalon mahallasi"])
    add_m("buxoro_t",     ["Romitan yo'li mahallasi", "Yangi Buxoro mahallasi",    "Paxta mahallasi"])
    add_m("gijduvon",     ["G'ijduvon mahallasi",     "Chorbog' mahallasi",        "Yangi G'ijduvon mahallasi"])
    add_m("jondor",       ["Jondor mahallasi",        "Qoratog' mahallasi",        "Baxt mahallasi"])
    add_m("kogon",        ["Kogon mahallasi",         "Temir yo'l mahallasi",      "Yangi Kogon mahallasi"])
    add_m("olot",         ["Olot mahallasi",          "Chorvador mahallasi",       "Umid mahallasi"])
    add_m("peshku",       ["Peshku mahallasi",        "Yangi Peshku mahallasi",    "Gulzor mahallasi"])
    add_m("qorovulbozor", ["Qorovulbozor mahallasi",  "Ko'hna mahallasi",          "Zafarobod mahallasi"])
    add_m("romitan",      ["Romitan mahallasi",       "Ipak yo'li mahallasi",      "Navbahor mahallasi"])
    add_m("shofirkon",    ["Shofirkon mahallasi",     "Yangi Shofirkon mahallasi", "Baraka mahallasi"])
    add_m("vobkent",      ["Vobkent mahallasi",       "Minora mahallasi",          "Yangi Vobkent mahallasi"])

    # ── ANDIJON VILOYATI ─────────────────────────────────────
    add_t("andijon", [
        ("Andijon shahri",      "andijon_sh"),
        ("Andijon tumani",      "andijon_t"),
        ("Asaka tumani",        "asaka"),
        ("Baliqchi tumani",     "baliqchi"),
        ("Bo'z tumani",         "boz"),
        ("Buloqboshi tumani",   "buloqboshi"),
        ("Jalaquduq tumani",    "jalaquduq"),
        ("Izboskan tumani",     "izboskan"),
        ("Xo'jaobod tumani",    "xojaobod"),
        ("Marhamat tumani",     "marhamat"),
        ("Oltinko'l tumani",    "oltinkol"),
        ("Paxtaobod tumani",    "paxtaobod"),
        ("Qo'rg'ontepa tumani", "qorgontepa"),
        ("Shahrixon tumani",    "shahrixon"),
        ("Ulug'nor tumani",     "ulugbek"),
    ])
    add_m("andijon_sh", ["Bobur mahallasi",          "Navro'z mahallasi",        "Ulug'bek mahallasi"])
    add_m("andijon_t",  ["Yangi Andijon mahallasi",  "Qo'rg'on mahallasi",       "Bahor mahallasi"])
    add_m("asaka",      ["Asaka mahallasi",          "GM mahallasi",             "Yangi Asaka mahallasi"])
    add_m("baliqchi",   ["Baliqchi mahallasi",       "Ko'l bo'yi mahallasi",     "Tinchlik mahallasi"])
    add_m("boz",        ["Bo'z mahallasi",           "Yangi Bo'z mahallasi",     "Mehr mahallasi"])
    add_m("buloqboshi", ["Buloqboshi mahallasi",     "Buloq mahallasi",          "Fayz mahallasi"])
    add_m("jalaquduq",  ["Jalaquduq mahallasi",      "Yangi qurilish mahallasi", "Saodat mahallasi"])
    add_m("izboskan",   ["Izboskan mahallasi",       "Yangi Izboskan mahallasi", "Guliston mahallasi"])
    add_m("xojaobod",   ["Xo'jaobod mahallasi",      "Obod mahallasi",           "Zafar mahallasi"])
    add_m("marhamat",   ["Marhamat mahallasi",       "Mehr mahallasi",           "Ko'klam mahallasi"])
    add_m("oltinkol",   ["Oltinko'l mahallasi",      "Oltin vodiy mahallasi",    "Istiqlol mahallasi"])
    add_m("paxtaobod",  ["Paxtaobod mahallasi",      "Dehqon mahallasi",         "Navbahor mahallasi"])
    add_m("qorgontepa", ["Qo'rg'ontepa mahallasi",   "Yangi qo'rg'on mahallasi", "Baxt mahallasi"])
    add_m("shahrixon",  ["Shahrixon mahallasi",      "Ipak yo'li mahallasi",     "Yangi Shahrixon mahallasi"])
    add_m("ulugbek",    ["Ulug'nor mahallasi",       "Tog' mahallasi",           "Yuksalish mahallasi"])

    # ── FARG'ONA VILOYATI ────────────────────────────────────
    add_t("fargona", [
        ("Farg'ona shahri",    "fargona_sh"),
        ("Farg'ona tumani",    "fargona_t"),
        ("Beshariq tumani",    "beshariq"),
        ("Bog'dod tumani",     "bogdod"),
        ("Buvayda tumani",     "buvayda"),
        ("Dang'ara tumani",    "dangara"),
        ("Furqat tumani",      "furqat"),
        ("Qo'shtepa tumani",   "qoshtepa"),
        ("Marg'ilon shahri",   "margilon"),
        ("Oltiariq tumani",    "oltiariq"),
        ("O'zbekiston tumani", "uzbekiston_t"),
        ("Quva tumani",        "quva"),
        ("Rishton tumani",     "rishton"),
        ("So'x tumani",        "sox"),
        ("Toshloq tumani",     "toshloq"),
        ("Uchko'prik tumani",  "uchkoprik"),
        ("Yozyovon tumani",    "yozyovon"),
        ("Qo'qon shahri",      "qoqon"),
    ])
    add_m("fargona_sh",   ["Mustaqillik mahallasi",    "Navro'z mahallasi",        "Sharq mahallasi"])
    add_m("fargona_t",    ["Yangi Farg'ona mahallasi", "Dehqon mahallasi",         "Bahor mahallasi"])
    add_m("beshariq",     ["Beshariq mahallasi",       "Yangi Beshariq mahallasi", "Gulzor mahallasi"])
    add_m("bogdod",       ["Bog'dod mahallasi",        "Bog' mahallasi",           "Yangi obod mahallasi"])
    add_m("buvayda",      ["Buvayda mahallasi",        "Ko'klam mahallasi",        "Tinchlik mahallasi"])
    add_m("dangara",      ["Dang'ara mahallasi",       "Yangi Dang'ara mahallasi", "Saodat mahallasi"])
    add_m("furqat",       ["Furqat mahallasi",         "Shoir mahallasi",          "Mehr mahallasi"])
    add_m("qoshtepa",     ["Qo'shtepa mahallasi",      "Yangi Qo'shtepa mahallasi","Navbahor mahallasi"])
    add_m("margilon",     ["Marg'ilon mahallasi",      "Ipak mahallasi",           "Karvon mahallasi"])
    add_m("oltiariq",     ["Oltiariq mahallasi",       "Baxt mahallasi",           "Yangi Oltiariq mahallasi"])
    add_m("uzbekiston_t", ["O'zbekiston mahallasi",    "Istiqlol mahallasi",       "Zafar mahallasi"])
    add_m("quva",         ["Quva mahallasi",           "Yangi Quva mahallasi",     "Navro'z mahallasi"])
    add_m("rishton",      ["Rishton mahallasi",        "Kulolchilik mahallasi",    "Yangi Rishton mahallasi"])
    add_m("sox",          ["So'x mahallasi",           "Tog' etagi mahallasi",     "Mevazor mahallasi"])
    add_m("toshloq",      ["Toshloq mahallasi",        "Yangi Toshloq mahallasi",  "Guliston mahallasi"])
    add_m("uchkoprik",    ["Uchko'prik mahallasi",     "Ko'prik mahallasi",        "Obod mahallasi"])
    add_m("yozyovon",     ["Yozyovon mahallasi",       "Yangi Yozyovon mahallasi", "Umid mahallasi"])
    add_m("qoqon",        ["Qo'qon mahallasi",         "Xon saroyi mahallasi",     "Ipak yo'li mahallasi"])

    # ── NAMANGAN VILOYATI ────────────────────────────────────
    add_t("namangan", [
        ("Namangan shahri",      "namangan_sh"),
        ("Chortoq tumani",       "chortoq"),
        ("Chust tumani",         "chust"),
        ("Kosonsoy tumani",      "kosonsoy"),
        ("Mingbuloq tumani",     "mingbuloq"),
        ("Namangan tumani",      "namangan_t"),
        ("Norin tumani",         "norin"),
        ("Pop tumani",           "pop"),
        ("To'raqo'rg'on tumani", "toraqorgon"),
        ("Uychi tumani",         "uychi"),
        ("Yangiqo'rg'on tumani", "yangiqorgon"),
    ])
    add_m("namangan_sh", ["Uychi mahallasi",           "Chust darvoza mahallasi",  "Bobur mahallasi"])
    add_m("chortoq",     ["Chortoq mahallasi",         "Yangi Chortoq mahallasi",  "Buloq mahallasi"])
    add_m("chust",       ["Chust mahallasi",           "Pichoqchilar mahallasi",   "Ko'hna Chust mahallasi"])
    add_m("kosonsoy",    ["Kosonsoy mahallasi",        "Daryo bo'yi mahallasi",    "Navbahor mahallasi"])
    add_m("mingbuloq",   ["Mingbuloq mahallasi",       "Buloqlar mahallasi",       "Yangi Mingbuloq mahallasi"])
    add_m("namangan_t",  ["Namangan tumani mahallasi", "Yangi turmush mahallasi",  "Bahor mahallasi"])
    add_m("norin",       ["Norin mahallasi",           "Tog' mahallasi",           "Soy bo'yi mahallasi"])
    add_m("pop",         ["Pop mahallasi",             "Yangi Pop mahallasi",      "Gulzor mahallasi"])
    add_m("toraqorgon",  ["To'raqo'rg'on mahallasi",   "Bozor mahallasi",          "Mehr mahallasi"])
    add_m("uychi",       ["Uychi mahallasi",           "Yangi Uychi mahallasi",    "Istiqlol mahallasi"])
    add_m("yangiqorgon", ["Yangiqo'rg'on mahallasi",   "Saodat mahallasi",         "Ko'klam mahallasi"])

    # ── QASHQADARYO VILOYATI ─────────────────────────────────
    add_t("qashqadaryo", [
        ("Qarshi shahri",     "qarshi_sh"),
        ("Chiroqchi tumani",  "chiroqchi"),
        ("Dehqonobod tumani", "dehqonobod"),
        ("G'uzor tumani",     "guzor"),
        ("Kasbi tumani",      "kasbi"),
        ("Kitob tumani",      "kitob"),
        ("Koson tumani",      "koson"),
        ("Mirishkor tumani",  "mirishkor"),
        ("Muborak tumani",    "muborak"),
        ("Nishon tumani",     "nishon"),
        ("Qarshi tumani",     "qarshi_t"),
        ("Qamashi tumani",    "qamashi"),
        ("Shahrisabz tumani", "shahrisabz"),
        ("Yakkabog' tumani",  "yakkabog"),
    ])
    add_m("qarshi_sh",  ["Markaziy mahallasi",        "Navruz mahallasi",          "Kashkadaryo mahallasi"])
    add_m("chiroqchi",  ["Chiroqchi mahallasi",       "Yangi Chiroqchi mahallasi", "Guliston mahallasi"])
    add_m("dehqonobod", ["Dehqonobod mahallasi",      "Dehqon mahallasi",          "Baxt mahallasi"])
    add_m("guzor",      ["G'uzor mahallasi",          "Yangi G'uzor mahallasi",    "Zafar mahallasi"])
    add_m("kasbi",      ["Kasbi mahallasi",           "Yangi Kasbi mahallasi",     "Tinchlik mahallasi"])
    add_m("kitob",      ["Kitob mahallasi",           "Shahrisabz darvoza mah.",   "Yangi Kitob mahallasi"])
    add_m("koson",      ["Koson mahallasi",           "Yangi Koson mahallasi",     "Navbahor mahallasi"])
    add_m("mirishkor",  ["Mirishkor mahallasi",       "Yangi Mirishkor mahallasi", "Umid mahallasi"])
    add_m("muborak",    ["Muborak mahallasi",         "Gaz mahallasi",             "Yangi Muborak mahallasi"])
    add_m("nishon",     ["Nishon mahallasi",          "Yangi Nishon mahallasi",    "Bahor mahallasi"])
    add_m("qarshi_t",   ["Qarshi tumani mahallasi",   "Qorabog' mahallasi",        "Istiqlol mahallasi"])
    add_m("qamashi",    ["Qamashi mahallasi",         "Yangi Qamashi mahallasi",   "Saodat mahallasi"])
    add_m("shahrisabz", ["Shahrisabz mahallasi",      "Oqsaroy mahallasi",         "Temur mahallasi"])
    add_m("yakkabog",   ["Yakkabog' mahallasi",       "Yangi Yakkabog' mahallasi", "Mehr mahallasi"])

    # ── SURXONDARYO VILOYATI (doc dan olingan to'liq ro'yxat) ────────────────
    add_t("surxondaryo", [
        ("Termiz shahri",      "termiz_sh"),
        ("Termiz tumani",      "termiz_t"),
        ("Angor tumani",       "angor"),
        ("Muzrabot tumani",    "muzrabot"),
        ("Sherobod tumani",    "sherobod"),
        ("Boysun tumani",      "boysun"),
        ("Qiziriq tumani",     "qiziriq"),
        ("Bandixon tumani",    "bandixon"),
        ("Jarqo'rg'on tumani", "jarqorgon"),
        ("Qumqo'rg'on tumani", "qumqorgon"),
        ("Oltinsoy tumani",    "oltinsoy"),
        ("Denov tumani",       "denov"),
        ("Sariosiyo tumani",   "sariosiyo"),
        ("Uzun tumani",        "uzun"),
        ("Sho'rchi tumani",    "shorchi"),
    ])

    add_m("termiz_sh", [
        "Боғзор", "Боғишамол", "Гулираъно", "Гулистон", "Мангузар", "Тупроққўрғон",
        "Ўзбекистон", "Чегара", "Мехробод", "Байналминал", "Дўстлик", "Наврўз",
        "Саховат", "Темир йўлчи", "Тинчлик", "Турон", "Шифокор", "Шодлик",
        "Жомий", "Аму сохиллари", "Жўйижангал", "Мажнунтол", "Маърифат", "Паттакесар",
        "Сурхон сохили", "Эски шаҳар", "Нурли келажак", "А.Авлоний", "А.Навоий", "Алпомиш",
        "Бўстон", "Жайхун", "Каттабоғ", "Кокилдор ота", "Намуна", "Фарход",
        "Юлдуз",
    ])
    add_m("termiz_t", [
        "Ат Термизий МФЙ", "Бунёдкор МФЙ", "М.Ештемиров МФЙ", "Мустакиллик МФЙ", "Намуна МФЙ", "Нурли Диёр МФЙ",
        "Қахрамон МФЙ", "Қўнгирот МФЙ", "Янгийер МФЙ", "Келажак МФЙ", "А.Темур МФЙ", "Айритом МФЙ",
        "Дустлик МФЙ", "Истиқлол МФЙ", "Қорахон МФЙ", "Қуёшли юрт МФЙ", "Термиз МФЙ", "Ш.Рашидов МФЙ",
        "Гулбахор МФЙ", "Халкобод МФЙ", "Нурафшон МФЙ", "Орол МФЙ", "Учқизил МФЙ", "Янги-хаёт МФЙ",
        "Янгиобод МФЙ", "Гулистон МФЙ", "Жуйжангал МФЙ", "Наврўз МФЙ", "Сабзипоя МФЙ", "Солиобод МФЙ",
    ])
    add_m("angor", [
        "Наврўз МФЙ", "Ўзбекистон", "Навбахор", "Шарқ гули", "Янгитурмуш", "Янгихаёт",
        "Қорабоғ", "Фаравон", "Қадимий Ангор", "Марказ", "Маданият", "Кайран",
        "Қўштегирмон", "Илғор", "Бахор", "Улуғбек", "Хўжанқон", "Янгиобод",
        "Қорасув", "Гулзор", "Юқори хўжақия", "Тўлқин", "Юқори таллашқон", "Юқори таллимарон",
        "Гиламбоб", "Гулистон", "Хамкон", "Таллашқон", "Карвон", "Зартепа",
        "Занг гиламбоб", "Қорақир", "Каттақум", "Дўстлик", "Чинобод", "Навшахар",
    ])
    add_m("muzrabot", [
        "Тонг юлдузи МФЙ", "Гулистон", "Файзиобод", "Орият", "Буюк ипак йўли", "Маданият",
        "Бодомзор", "Оби ҳаёт МФЙ", "Фидокор", "Дарбанд МФЙ",
        "Музработ дарвоза МФЙ", "Мустақиллик", "Алпомиш", "Янги диёр МФЙ", "Нурли ҳаёт МФЙ", "Дўстлик",
        "Янгиер МФЙ", "Обод турмуш МФЙ", "Чегарачи", "Яккатол МФЙ", "Дехқонобод МФЙ", "Мехригиёх",
        "Янги ҳаёт МФЙ", "Наврўз МФЙ", "Халқ йўли МФЙ", "Боғи эрам МФЙ", "Дуоба МФЙ", "Олмазор МФЙ",
        "Ат-Термизий", "Анорзор", "Юртим жамоли", "Юлчи", "Шаффоф",
        "Тонг юлдузи МФЙ",
    ])
    add_m("sherobod", [
        "Буюк Ипак йўли", "Баҳор", "Қўрғон", "Хўжги", "Ёшлик", "Ғамбур",
        "Катта хаёт", "Дўстлик", "Тароқли", "Галагузар", "Чағатой", "Мажнунтол",
        "Ғўрин-Гиламбоб", "Бойбулоқ", "Балхигузар", "Чуқуркўл", "Чўмишли", "Меҳнатобод",
        "Гулчинор", "Деҳконариқ", "Навбур", "Хакимобод", "Чўйинчи", "Қишлоқбозор",
        "Олтинвоха", "Мехрабод", "Шеробод", "Истиқбол", "Қуллуқшо", "Хўжақия-1",
        "Нуртепа", "Катта боғ", "Оқтепа", "Ғуржак-1", "Гулистон", "Ғуржак-2",
        "Узунсой", "Уч ёғоч", "Пошхурт", "Зарабоғ", "Қизил олма", "Қарабоғ",
        "Чорбоғ", "Вандоб", "Хўжақия-2", "Ойинли", "Боғиобод", "Бойқишлоқ",
    ])
    add_m("boysun", [
        "Газа МФЙ", "Пулхоким МФЙ", "Даштиғоз МФЙ", "Инкабод МФЙ", "Дуоба МФЙ", "Хўжаидод МФЙ",
        "Деҳиболо МФЙ", "Ўрмончи МФЙ", "Авлод МФЙ", "Сариосиё МФЙ", "Кўчкак МФЙ", "Боғиболо МФЙ",
        "Кофрун МФЙ", "Пасурхи МФЙ", "Ширинобод МФЙ", "Бибиширин МФЙ", "Бошработ МФЙ", "Тўда МФЙ",
        "Сайроб МФЙ", "Мунчоқ МФЙ", "Чилонзор МФЙ", "Хўжабулғон МФЙ", "Темир Дарвоза МФЙ", "Дарбанд МФЙ",
        "Даҳнаижом МФЙ", "Шифобулоқ МФЙ", "Юқори Мачай МФЙ", "Ўрта Мачай", "Кизилнавр МФЙ", "Тиллокамар МФЙ",
        "Шўрсой МФЙ", "Пойгабоши МФЙ", "Оби МФЙ", "Косиблар МФЙ", "Тузбозор МФЙ", "Тоғчи МФЙ",
        "Чорчинор МФЙ", "Ариқ-усти МФЙ", "Мустақиллик МФЙ",
    ])
    add_m("qiziriq", [
        "Қорасув", "Гулобод", "Заробод", "Такия", "Хамкон", "Наврўз",
        "Янгиобод", "Истиқлол", "Тинчлик", "Боғбонлар юрти", "Боғистон", "Буюк келажак",
        "Гулзор", "Янги ҳаёт", "Истара", "Кармаки", "Яккатерак", "Мустақиллик",
        "Оқжар", "Янгикент", "Йетимқум", "Гиламбоб", "Халқобод", "Зартепа",
        "Кунчиқиш", "Зарбдор", "Дўстлик", "Қишлоқозон", "Работак", "Шодлик",
        "Янги турмуш",
    ])
    add_m("bandixon", [
        "Бектепа", "Бандихон", "Обод турмуш", "Фаравон", "Бахористон", "Сарой",
        "Хўжаипок", "Навбахор", "Полвонтош", "Обод юрт", "Зевар", "Бағрикенг",
        "Бирдамлик", "Пахтакор", "Чинор", "Ўрғилсой", "Гулбоғ", "Қалдирғоч",
        "Лимонзор", "Наврўз", "Қудуқсой", "Обикор",
    ])
    add_m("jarqorgon", [
        "Дўстлик МФЙ", "Истиқлол МФЙ", "Янгиобод МФЙ", "Пахтазавод МФЙ", "Нурли диёр МФЙ", "Сурхон сохили МФЙ",
        "Наврўз МФЙ", "Улуғбек МФЙ", "Маслаҳаттепа МФЙ", "Ўрикли МФЙ", "Марказий Сурхон МФЙ", "Кунчиқиш МФЙ",
        "Порлоқ юлдузи МФЙ", "Мингчинор МФЙ", "Хўжақишлоқ МФЙ", "Меҳнатобод МФЙ", "Боймоқли МФЙ", "Янгиариқ МФЙ",
        "Эскиқишлоқ МФЙ", "Қумқишлоқ МФЙ", "Авлод МФЙ", "Жинжактепа МФЙ", "Қораёғоч МФЙ", "Маданият МФЙ",
        "Хайитобод МФЙ", "Қорақурсоқ МФЙ", "Қораёнтоқ МФЙ", "Оқтепа МФЙ", "Дам МФЙ", "Қўлдовли МФЙ",
        "Яшнаобод МФЙ", "Камар МФЙ", "Исмоилтепа МФЙ", "Меҳнат рохат МФЙ", "Бешбулоқ МФЙ", "Ўзбекистон МФЙ",
        "Лойқанд МФЙ", "Дехқонобод МФЙ", "Гулситон МФЙ", "Олтинтепа МФЙ", "Қўштепа МФЙ", "Полвонлар юрти МФЙ",
        "А.Навоий МФЙ", "Жарқўрғон минораси МФЙ", "Зартепа МФЙ", "Гулховуз МФЙ", "Намуна МФЙ", "Қорабуро МФЙ",
        "Соқчи МФЙ", "Ғур ғур МФЙ", "Оби хаёт МФЙ", "Обод Гузар МФЙ", "Ёшлик МФЙ",
        "Матонат МФЙ", "Офтобқўрғон МФЙ", "Узумзор МФЙ", "Нефтчилар МФЙ", "Бобур МФЙ", "Жануб қалқонлари МФЙ",
        "Янгиусул МФЙ", "Янгитурмуш МФЙ", "Боботоғ МФЙ", "Янгиқишлоқ МФЙ", "Халқобод МФЙ", "Мустақиллик МФЙ",
    ])
    add_m("qumqorgon", [
        "Ачамойли", "Бустон", "Дўстлик", "Имомтепа", "Кўганли", "Мунчқтепа",
        "Боботоғ", "Янги шахар", "Сурхон сохили", "Азларсой", "Гулистон", "Гултепа",
        "Хунармандлар", "Юксалиш", "Ҳуррият", "Оқтом", "Саховат мфй", "Халаки",
        "Хўжақишлоқ", "Шерозий", "Элобод", "Янги авлод", "Мехрабод", "Тўда",
        "Исломобод", "Ғалаба", "Жарқишлоқ", "Хўжамулки", "Боболочин", "Тўғон",
        "Нефтчилар", "Боғаро", "Мустақиллик", "Янгиер", "Давлатсой", "Боймоқли мфй",
        "Жийдали", "Янгихаёт", "Умид нихоллари", "Арслонбойли", "Ариқошган", "Чўкирли",
        "Улуғбек", "Жалоир", "Ўзбекистон 5 йиллиги", "Нурли диёр", "Халқобод", "Истиқлол",
        "Уяс", "Арпапоя", "Беш қахрамон", "Пахтаобод", "Тайфанг", "Жозиба",
        "Пастхам", "Қарсоқли", "Каттакўл", "Навбахор", "Ғалаба", "Ҳуррият",
    ])
    add_m("oltinsoy", [
        "Гулобод МФЙ", "Халқобод МФЙ", "Миршоди МФЙ", "Шохча МФЙ", "Карсаган МФЙ", "Янгиариқ МФЙ",
        "Хўжайпок МФЙ", "Жилибулоқ МФЙ", "Ботош МФЙ", "Бибизайнаб МФЙ", "Оқарбулоқ МФЙ", "А.Бўтаев МФЙ",
        "Қоратепа МФЙ", "Маданият МФЙ", "Жиянбобо МФЙ", "Гулистон МФЙ", "Наврйз МФЙ", "Янгиқурилиш МФЙ",
        "Беш бола пахлавон МФЙ", "Мустақилликнинг 10 йиллиги МФЙ", "Қурама-1 МФЙ", "Обод турмуш МФЙ",
        "Қизилтепа МФЙ", "Гулчечак МФЙ", "Баркамол авлод МФЙ", "Пахловон МФЙ", "Тоғай Мурод МФЙ",
        "Мингчинор МФЙ", "Якка-тут МФЙ", "Шакарқамиш МФЙ", "Олмазор МФЙ", "Хидиршо МФЙ",
        "Дўғоба МФЙ", "Экраз МФЙ", "Сайрак МФЙ", "Овчи МФЙ", "Мўминқул МФЙ", "Мармин МФЙ",
        "Жобу МФЙ", "Нурафшон МФЙ", "Ипоқ МФЙ", "Чеп МФЙ", "Обшир МФЙ", "Зардақул МФЙ",
        "Соҳибкор МФЙ", "Қўшарча МФЙ", "Тўхтамиш МФЙ", "Чинор МФЙ", "Катта Вахшивор МФЙ",
        "Обод Вахшивор", "Ҳайрондара МФЙ", "Қорлиқ МФЙ", "Бўстон МФЙ", "Қумпайкал МФЙ",
    ])
    add_m("denov", [
        "Боғи нав", "Ўрикзор", "Қуёшли юрт", "Меҳр-оқибат", "Истикбол", "Жаматак",
        "Тасмасой", "Чоргул", "Чим", "Дунётепа", "Янги Хазарбог", "Ковунлисой",
        "Чамбил", "Янги Кишлок", "Ох том", "Навбахор", "Боғи Эрам", "Сўфий Оллоҳёр",
        "Нурли манзил", "З.М.Бобур", "Ибн-Сино", "Лупон", "Истиклол юлдузи", "Ўзбекистон",
        "Шахринав", "Чашмасор", "Себзор", "Минора", "Бўстон", "Ката-карши",
        "Гулобод", "Буюк замин", "Елобод", "Урта кишлок", "Ўзгариш", "Ободон",
        "Янгиобод", "Дустлик", "Юрчи", "Файзли", "Гулистон", "Лагмон ота",
        "Боги шамол", "Водий", "Оловуддин", "Кайтмас", "Буюк Ипак йўли", "Чунтош",
        "Кизилжар", "Корахон", "Намуна", "Янгихаёт", "Баҳаристон", "Тотувлик",
        "Навнихол", "Корабоғтепа", "Обод турмуш", "Сурхон", "Қўзичоқли",
        "Хўжахалки", "Шамоли", "Пахтакураш", "Чукур кишлок", "Остона", "Намозгох",
        "Сурнайтепа", "Чағониён", "Янги Ариқ", "Захартепа", "Коракуз", "Зарафшон",
        "Кизилгул", "Тинчлик", "Сурхон-диёр", "Лочин", "Ёшлик", "Янгикуч",
        "Мукумий", "Мингбулок", "Озод", "Оққўрғон", "Саноатчилик", "Буюк келажак",
        "Лолазор", "Нуристон", "А.Жомий", "Сина-1", "Сумбула", "Файзобод",
        "Кукабулок", "Ушор", "Куёвсус", "Дашти Чинор", "Дахана", "Мехатобод",
        "Соҳибкор", "Ойбарак",
    ])
    add_m("sariosiyo", [
        "Гулобод МФЙ", "Хуфар МФЙ", "Янги хаёт МФЙ", "Нуробод МФЙ", "Себзор МФЙ", "Нодирабегим МФЙ",
        "Эхтиром МФЙ", "Боғиобод МФЙ", "Нилу МФЙ", "Хонжиза МФЙ", "Чош МФЙ", "Маланд МФЙ",
        "Карш МФЙ", "Тортули МФЙ", "Дўстлик МФЙ", "Боғистон МФЙ", "Чилонзор МФЙ", "Шабнам МФЙ",
        "Боғиширин МФЙ", "Субхидам МФЙ", "Сангардак МФЙ", "Халқабод МФЙ", "Лочин МФЙ", "Жаннатмакон МФЙ",
        "Хулкар МФЙ", "Маржона МФЙ", "Сарижар МФЙ", "Келажак сари МФЙ", "Анорзор МФЙ", "Буйрапуш МФЙ",
        "Нилова МФЙ", "Боғисамарқанд МФЙ", "Ёқутли боғ МФЙ", "Теракзор МФЙ", "Шохжахон МФЙ", "Шарафобод МФЙ",
        "Шоқишлоқ МФЙ", "Ширин МФЙ", "Хамкорлик МФЙ", "Хуршид МФЙ", "Нихолзор МФЙ", "Дарагистон МФЙ",
        "Кончилар МФЙ", "Боғишамол МФЙ", "Феруз МФЙ", "Бойсунобод МФЙ", "Маданкон МФЙ", "Биллур МФЙ",
        "М.Улуғбек МФЙ", "Афросиёб МФЙ", "Мехршавқат МФЙ", "Аеропорт МФЙ", "А.Навоий МФЙ", "Турмушобод МФЙ",
        "Дийдор МФЙ", "Лутфикор МФЙ", "Нурбулоқ МФЙ", "Галубутта МФЙ", "Шарқ юлдузи МФЙ", "С.Шерозий МФЙ",
        "Шахриобод МФЙ",
    ])
    add_m("uzun", [
        "Чинор МФЙ", "Кичик Жончека МФЙ", "Обод юрт МФЙ", "Чақар МФЙ", "Деҳқон МФЙ", "Бешкапа МФЙ",
        "Мустақилликнинг 22 йиллиги МФЙ", "Оқостона МФЙ", "Серхаракат МФЙ", "Мустақиллик МФЙ",
        "Саховат МФЙ", "Янгишахар МФЙ", "Обизаранг МФЙ", "Қарашиқ МФЙ", "Янгийўл МФЙ", "Дустлик МФЙ",
        "Истиқлол МФЙ", "Хатиб Қахромон МФЙ", "Тожикобод МФЙ", "Янги Куч МФЙ", "Янги хаёт МФЙ",
        "Гулистон МФЙ", "Узунқишлоқ МФЙ", "Томчи МФЙ", "Янгирўзғор МФЙ", "Меҳнат МФЙ",
        "Маландиён МФЙ", "Ўланқул МФЙ", "Нурафшон МФЙ", "Файзова МФЙ", "Сурхон МФЙ", "Файзобод МФЙ",
        "Маданий Турмуш МФЙ", "Хурсанд МФЙ", "Янги обод МФЙ", "Оқмачит МФЙ", "Боботоғ МФЙ",
        "Толтугай МФЙ", "Урмончи МФЙ", "Хужақулсин МФЙ", "Дуғоб МФЙ", "Жийдабулоқ МФЙ",
        "Заркамар МФЙ", "Пахловон МФЙ", "Нурли келажак МФЙ", "Ўзбекистон МФЙ", "Ёшлик МФЙ",
        "Навруз МФЙ", "Эркинлик МФЙ", "Бохористон МФЙ", "Иттифоқ МФЙ",
    ])
    add_m("shorchi", [
        "Konobod", "Tolli", "Oliy ximmat", "Guliston", "Qo'shtegirmon", "Tamaddun",
        "Oftobmakon", "To'la", "Yangiariq", "Olatemir", "Yalti", "Egarchi",
        "Kushon", "Oqtumshuq", "Elbayon", "G'armaqo'rg'on", "Oynako'l", "Go'zallik",
        "Savurtepa", "Qoraariq", "Xurlik", "Bunyodkor", "Do'stlik", "Obodon",
        "Shaldiroq", "Yoshg'ayrat", "Katta Savur", "Zarbdor", "Baxshtepa", "Baxshtepa 1",
        "Saksonkapa", "Kakan", "Joyilma", "Qoqaydi", "Oqkamar", "Oqqo'rg'on",
        "Jarqishloq", "Sovjironbobo", "Yakkabog'", "Bobur", "Bo'ston", "Ibn Sino",
        "Navoiy", "Xayrobod", "Ko'klam", "Laylakxona", "Ozod", "Ezgulik",
        "Xushchekka", "Tamshush", "Bobotog'", "Navro'z", "Shakarko'l",
    ])

    # ── JIZZAX VILOYATI ──────────────────────────────────────
    add_t("jizzax", [
        ("Jizzax shahri",          "jizzax_sh"),
        ("Arnasoy tumani",         "arnasoy"),
        ("Baxmal tumani",          "baxmal"),
        ("Do'stlik tumani",        "dostlik"),
        ("Forish tumani",          "forish"),
        ("G'allaorol tumani",      "gallaorol"),
        ("Sharof Rashidov tumani", "sharof_rashidov"),
        ("Jizzax tumani",          "jizzax_t"),
        ("Mirzacho'l tumani",      "mirzachol"),
        ("Paxtakor tumani",        "paxtakor"),
        ("Yangiobod tumani",       "yangiobod"),
        ("Zomin tumani",           "zomin"),
        ("Zarbdor tumani",         "zarbdor"),
    ])
    add_m("jizzax_sh",       ["Markaziy mahallasi",         "Ipak yo'li mahallasi",      "Sharq mahallasi"])
    add_m("arnasoy",         ["Arnasoy mahallasi",          "Ko'l bo'yi mahallasi",      "Yangi Arnasoy mahallasi"])
    add_m("baxmal",          ["Baxmal mahallasi",           "Tog' etagi mahallasi",      "Yangi Baxmal mahallasi"])
    add_m("dostlik",         ["Do'stlik mahallasi",         "Yangi Do'stlik mahallasi",  "Bahor mahallasi"])
    add_m("forish",          ["Forish mahallasi",           "Yangi Forish mahallasi",    "Navbahor mahallasi"])
    add_m("gallaorol",       ["G'allaorol mahallasi",       "Yangi G'allaorol mahallasi","Zafar mahallasi"])
    add_m("sharof_rashidov", ["Sharof Rashidov mahallasi",  "Yangi qurilish mahallasi",  "Guliston mahallasi"])
    add_m("jizzax_t",        ["Jizzax tumani mahallasi",    "Yangi turmush mahallasi",   "Istiqlol mahallasi"])
    add_m("mirzachol",       ["Mirzacho'l mahallasi",       "Yangi Mirzacho'l mahallasi","Saodat mahallasi"])
    add_m("paxtakor",        ["Paxtakor mahallasi",         "Dehqon mahallasi",          "Mehr mahallasi"])
    add_m("yangiobod",       ["Yangiobod mahallasi",        "Yangi Yangiobod mahallasi", "Umid mahallasi"])
    add_m("zomin",           ["Zomin mahallasi",            "Tog' mahallasi",            "Ko'klam mahallasi"])
    add_m("zarbdor",         ["Zarbdor mahallasi",          "Yangi Zarbdor mahallasi",   "Tinchlik mahallasi"])

    # ── SIRDARYO VILOYATI ────────────────────────────────────
    add_t("sirdaryo", [
        ("Guliston shahri",   "guliston_sh"),
        ("Baxt tumani",       "baxt"),
        ("Boyovut tumani",    "boyovut"),
        ("Guliston tumani",   "guliston_t"),
        ("Xovos tumani",      "xovos"),
        ("Mirzaobod tumani",  "mirzaobod"),
        ("Oqoltin tumani",    "oqoltin"),
        ("Sardoba tumani",    "sardoba"),
        ("Sayxunobod tumani", "sayxunobod"),
        ("Shirin shahri",     "shirin"),
    ])
    add_m("guliston_sh", ["Guliston mahallasi",        "Markaziy mahallasi",          "Yangi Guliston mahallasi"])
    add_m("baxt",        ["Baxt mahallasi",            "Yangi Baxt mahallasi",        "Bahor mahallasi"])
    add_m("boyovut",     ["Boyovut mahallasi",         "Yangi Boyovut mahallasi",     "Navbahor mahallasi"])
    add_m("guliston_t",  ["Guliston tumani mahallasi", "Yangi turmush mahallasi",     "Zafar mahallasi"])
    add_m("xovos",       ["Xovos mahallasi",           "Yangi Xovos mahallasi",       "Tinchlik mahallasi"])
    add_m("mirzaobod",   ["Mirzaobod mahallasi",       "Yangi Mirzaobod mahallasi",   "Istiqlol mahallasi"])
    add_m("oqoltin",     ["Oqoltin mahallasi",         "Yangi Oqoltin mahallasi",     "Mehr mahallasi"])
    add_m("sardoba",     ["Sardoba mahallasi",         "Yangi Sardoba mahallasi",     "Saodat mahallasi"])
    add_m("sayxunobod",  ["Sayxunobod mahallasi",      "Yangi Sayxunobod mahallasi",  "Ko'klam mahallasi"])
    add_m("shirin",      ["Shirin mahallasi",          "Kimyo mahallasi",             "Yangi Shirin mahallasi"])

    # ── NAVOIY VILOYATI ──────────────────────────────────────
    add_t("navoiy", [
        ("Navoiy shahri",    "navoiy_sh"),
        ("Karmana tumani",   "karmana"),
        ("Konimex tumani",   "konimex"),
        ("Navbahor tumani",  "navbahor_t"),
        ("Nurota tumani",    "nurota"),
        ("Qiziltepa tumani", "qiziltepa"),
        ("Tomdi tumani",     "tomdi"),
        ("Uchquduq tumani",  "uchquduq"),
        ("Xatirchi tumani",  "xatirchi"),
        ("Zarafshon shahri", "zarafshon"),
    ])
    add_m("navoiy_sh",  ["Navoiy mahallasi",       "Kimyogar mahallasi",         "Yangi Navoiy mahallasi"])
    add_m("karmana",    ["Karmana mahallasi",      "Yangi Karmana mahallasi",    "Gulzor mahallasi"])
    add_m("konimex",    ["Konimex mahallasi",      "Yangi Konimex mahallasi",    "Tinchlik mahallasi"])
    add_m("navbahor_t", ["Navbahor mahallasi",     "Yangi Navbahor mahallasi",   "Bahor mahallasi"])
    add_m("nurota",     ["Nurota mahallasi",       "Chashma mahallasi",          "Ko'hna Nurota mahallasi"])
    add_m("qiziltepa",  ["Qiziltepa mahallasi",    "Yangi Qiziltepa mahallasi",  "Mehr mahallasi"])
    add_m("tomdi",      ["Tomdi mahallasi",        "Yangi Tomdi mahallasi",      "Umid mahallasi"])
    add_m("uchquduq",   ["Uchquduq mahallasi",     "Kondensator mahallasi",      "Yangi Uchquduq mahallasi"])
    add_m("xatirchi",   ["Xatirchi mahallasi",     "Yangi Xatirchi mahallasi",   "Navro'z mahallasi"])
    add_m("zarafshon",  ["Zarafshon mahallasi",    "Oltin mahallasi",            "Yangi Zarafshon mahallasi"])

    # ── XORAZM VILOYATI ──────────────────────────────────────
    add_t("xorazm", [
        ("Urganch shahri",     "urganch_sh"),
        ("Bog'ot tumani",      "bogot"),
        ("Gurlan tumani",      "gurlan"),
        ("Hazorasp tumani",    "hazorasp"),
        ("Xiva tumani",        "xiva"),
        ("Xonqa tumani",       "xonqa"),
        ("Qo'shko'pir tumani", "qoshkopir"),
        ("Shovot tumani",      "shovot"),
        ("Tuproqqal'a tumani", "tuproqqala"),
        ("Urganch tumani",     "urganch_t"),
        ("Yang'ariq tumani",   "yangariq"),
        ("Yangibozor tumani",  "yangibozor"),
    ])
    add_m("urganch_sh", ["Markaziy mahallasi",            "Xorazm mahallasi",           "Yangi Urganch mahallasi"])
    add_m("bogot",      ["Bog'ot mahallasi",              "Yangi Bog'ot mahallasi",     "Gulzor mahallasi"])
    add_m("gurlan",     ["Gurlan mahallasi",              "Yangi Gurlan mahallasi",     "Navbahor mahallasi"])
    add_m("hazorasp",   ["Hazorasp mahallasi",            "Qal'a mahallasi",            "Yangi Hazorasp mahallasi"])
    add_m("xiva",       ["Xiva mahallasi",                "Ichan qal'a mahallasi",      "Yangi Xiva mahallasi"])
    add_m("xonqa",      ["Xonqa mahallasi",               "Yangi Xonqa mahallasi",      "Baxt mahallasi"])
    add_m("qoshkopir",  ["Qo'shko'pir mahallasi",         "Yangi Qo'shko'pir mahallasi","Tinchlik mahallasi"])
    add_m("shovot",     ["Shovot mahallasi",              "Yangi Shovot mahallasi",     "Mehr mahallasi"])
    add_m("tuproqqala", ["Tuproqqal'a mahallasi",         "Qadimiy qal'a mahallasi",    "Yangi Tuproqqal'a mahallasi"])
    add_m("urganch_t",  ["Urganch tumani mahallasi",      "Yangi turmush mahallasi",    "Istiqlol mahallasi"])
    add_m("yangariq",   ["Yang'ariq mahallasi",           "Yangi Yang'ariq mahallasi",  "Saodat mahallasi"])
    add_m("yangibozor", ["Yangibozor mahallasi",          "Yangi Yangibozor mahallasi", "Ko'klam mahallasi"])

    conn.commit()
    c.execute("SELECT COUNT(*) FROM viloyatlar")
    v = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM tumanlar")
    t = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM mahallalar")
    m = c.fetchone()[0]
    conn.close()
    print(f"✅ {v} ta viloyat | {t} ta tuman | {m} ta mahalla qo'shildi!")


# ============================================================
#  🔧  YORDAMCHI
# ============================================================
def is_admin(uid: int) -> bool:
    return uid in ADMIN_IDS


def update_user(user) -> None:
    conn = db_connect()
    conn.execute(
        """INSERT INTO foydalanuvchilar (user_id, full_name, username)
           VALUES (?,?,?)
           ON CONFLICT(user_id) DO UPDATE SET
               full_name=excluded.full_name,
               username=excluded.username,
               last_seen=CURRENT_TIMESTAMP""",
        (user.id, user.full_name, user.username),
    )
    conn.commit()
    conn.close()


def main_kb(adm: bool = False) -> InlineKeyboardMarkup:
    kb = [
        [InlineKeyboardButton("🗺️ Viloyatlar ro'yxati",               callback_data="viloyatlar")],
        [InlineKeyboardButton("🔍 Qidirish",                           callback_data="qidirish")],
        [InlineKeyboardButton("📊 Statistika",                         callback_data="statistika")],
        [InlineKeyboardButton("ℹ️ Ma'lumot",                           callback_data="malumot")],
    ]
    if adm:
        kb.append([InlineKeyboardButton("👨‍💼 Admin panel", callback_data="admin_panel")])
    return InlineKeyboardMarkup(kb)


def grid(btns: list, cols: int = 2) -> list:
    rows = []
    for i in range(0, len(btns), cols):
        rows.append(btns[i : i + cols])
    return rows


# ============================================================
#  📱  /start   /admin
# ============================================================
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    update_user(update.effective_user)
    await update.message.reply_text(
        "🇺🇿 <b>O'zbekiston Respublikasi\nMahalla Xodimlari Boti</b>\n\n"
        "Quyidagi bo'limlardan birini tanlang:",
        parse_mode="HTML",
        reply_markup=main_kb(is_admin(update.effective_user.id)),
    )


async def admin_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔️ Sizga ruxsat yo'q!")
        return
    await update.message.reply_text(
        "👨‍💼 <b>Admin panel</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏘️ Mahallalarni boshqarish", callback_data="admin_mahallalar")],
            [InlineKeyboardButton("👥 Xodimlarni tahrirlash",   callback_data="admin_xodimlar")],
            [InlineKeyboardButton("📊 Statistika",              callback_data="statistika")],
            [InlineKeyboardButton("🔙 Bosh sahifa",             callback_data="back_main")],
        ]),
    )


# ============================================================
#  🗺️  VILOYATLAR
# ============================================================
async def show_viloyatlar(query) -> None:
    conn = db_connect()
    rows = conn.execute(
        "SELECT viloyat_id, viloyat_nomi FROM viloyatlar ORDER BY viloyat_id"
    ).fetchall()
    conn.close()

    kb = [[InlineKeyboardButton(
        "🏛 Qoraqalpog'iston Respublikasi 🔗",
        url=QORAQALPOGISTON_URL,
    )]]

    btns = [
        InlineKeyboardButton(f"⛪️ {r['viloyat_nomi']}", callback_data=f"v_{r['viloyat_id']}")
        for r in rows
    ]
    kb += grid(btns, cols=2)
    kb.append([InlineKeyboardButton("🔙 Ortga", callback_data="back_main")])

    await query.edit_message_text(
        "🗺️ <b>Viloyatni tanlang</b>\n<i>🔗 — tashqi bot</i>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


# ============================================================
#  🏘️  TUMANLAR
# ============================================================
async def show_tumanlar(query, viloyat_id: int) -> None:
    conn = db_connect()
    vnomi = conn.execute(
        "SELECT viloyat_nomi FROM viloyatlar WHERE viloyat_id=?", (viloyat_id,)
    ).fetchone()["viloyat_nomi"]
    tumanlar = conn.execute(
        "SELECT tuman_id, tuman_nomi FROM tumanlar WHERE viloyat_id=? ORDER BY tuman_nomi",
        (viloyat_id,),
    ).fetchall()
    conn.close()

    if not tumanlar:
        await query.edit_message_text(
            f"🏙️ <b>{vnomi}</b>\n\n⚠️ Tumanlar hali qo'shilmagan.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Ortga", callback_data="viloyatlar")
            ]]),
        )
        return

    btns = [
        InlineKeyboardButton(f"🏘️ {r['tuman_nomi']}", callback_data=f"t_{r['tuman_id']}")
        for r in tumanlar
    ]
    kb = grid(btns, cols=2)
    kb.append([InlineKeyboardButton("🔙 Ortga", callback_data="viloyatlar")])

    await query.edit_message_text(
        f"🏙️ <b>{vnomi}</b> ({len(tumanlar)} ta tuman)\n\nTumanni tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


# ============================================================
#  🏠  MAHALLALAR
# ============================================================
async def show_mahallalar(query, tuman_id: int) -> None:
    conn = db_connect()
    trow = conn.execute(
        "SELECT tuman_nomi, viloyat_id FROM tumanlar WHERE tuman_id=?", (tuman_id,)
    ).fetchone()
    tnomi, viloyat_id = trow["tuman_nomi"], trow["viloyat_id"]

    mahallalar = conn.execute(
        """SELECT m.mahalla_id, m.mahalla_nomi
           FROM mahallalar m
           WHERE m.tuman_id = ?
           ORDER BY m.mahalla_nomi""",
        (tuman_id,),
    ).fetchall()
    conn.close()

    if not mahallalar:
        await query.edit_message_text(
            f"🏘️ <b>{tnomi}</b>\n\n⚠️ Mahallalar hali qo'shilmagan.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Ortga", callback_data=f"v_{viloyat_id}")
            ]]),
        )
        return

    btns = [
        InlineKeyboardButton(
            f"🏠 {r['mahalla_nomi']}",
            callback_data=f"m_{r['mahalla_id']}",
        )
        for r in mahallalar
    ]
    kb = grid(btns, cols=2)
    kb.append([InlineKeyboardButton("🔙 Ortga", callback_data=f"v_{viloyat_id}")])

    await query.edit_message_text(
        f"🏘️ <b>{tnomi}</b> ({len(mahallalar)} ta mahalla)\n\nMahallani tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


# ============================================================
#  👥  XODIMLAR
# ============================================================
async def show_xodimlar(query, mahalla_id: int) -> None:
    conn = db_connect()
    info = conn.execute(
        """SELECT m.mahalla_nomi, t.tuman_nomi, v.viloyat_nomi, t.tuman_id
           FROM mahallalar m
           JOIN tumanlar t   ON m.tuman_id   = t.tuman_id
           JOIN viloyatlar v ON t.viloyat_id = v.viloyat_id
           WHERE m.mahalla_id = ?""",
        (mahalla_id,),
    ).fetchone()
    xodimlar = conn.execute(
        "SELECT position, full_name, phone FROM xodimlar WHERE mahalla_id=? ORDER BY xodim_id",
        (mahalla_id,),
    ).fetchall()
    conn.close()

    ICONS = ["👨‍💼", "📋", "💵", "👩‍💼", "👨‍💼", "📚", "💰"]
    matn = (
        f"🏠 <b>{info['mahalla_nomi']}</b>\n"
        f"🏘️ {info['tuman_nomi']} | 🏙️ {info['viloyat_nomi']}\n"
        f"{'─' * 28}\n"
    )
    for i, x in enumerate(xodimlar):
        holat = "✅" if x["full_name"] != "VAKANT" else "❌"
        matn += (
            f"\n{ICONS[i % len(ICONS)]} <b>{x['position']}</b> {holat}\n"
            f"   👤 {x['full_name']}\n"
            f"   📞 {x['phone']}\n"
        )
    if len(matn) > 4000:
        matn = matn[:4000] + "\n..."

    await query.edit_message_text(
        matn,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Ortga", callback_data=f"t_{info['tuman_id']}")
        ]]),
    )


# ============================================================
#  📊  STATISTIKA
# ============================================================
async def show_statistika(query) -> None:
    conn  = db_connect()
    v     = conn.execute("SELECT COUNT(*) FROM viloyatlar").fetchone()[0]
    t     = conn.execute("SELECT COUNT(*) FROM tumanlar").fetchone()[0]
    m     = conn.execute("SELECT COUNT(*) FROM mahallalar").fetchone()[0]
    x     = conn.execute("SELECT COUNT(*) FROM xodimlar WHERE full_name != 'VAKANT'").fetchone()[0]
    x_all = conn.execute("SELECT COUNT(*) FROM xodimlar").fetchone()[0]
    u     = conn.execute("SELECT COUNT(*) FROM foydalanuvchilar").fetchone()[0]
    conn.close()

    await query.edit_message_text(
        f"📊 <b>Statistika</b>\n\n"
        f"⛪️ Viloyatlar:        <b>{v + 1} ta</b>\n"
        f"🏘️ Tumanlar:          <b>{t} ta</b>\n"
        f"🏠 Mahallalar:        <b>{m} ta</b>\n"
        f"👥 To'ldirilgan xod.: <b>{x} / {x_all} ta</b>\n"
        f"📱 Foydalanuvchilar:  <b>{u} ta</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Ortga", callback_data="back_main")
        ]]),
    )


# ============================================================
#  🔍  QIDIRISH
# ============================================================
async def show_qidirish(query) -> None:
    await query.edit_message_text(
        "🔍 <b>Qidirish</b>\n\n"
        "Mahalla, tuman yoki viloyat nomini kiriting.\n"
        "Masalan: <i>Termiz</i> yoki <i>Toshkent</i>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Ortga", callback_data="back_main")
        ]]),
    )


async def do_search(update: Update, text: str) -> None:
    conn    = db_connect()
    pattern = f"%{text}%"

    viloyatlar = conn.execute(
        "SELECT viloyat_id, viloyat_nomi FROM viloyatlar "
        "WHERE viloyat_nomi LIKE ? ORDER BY viloyat_nomi LIMIT 5",
        (pattern,),
    ).fetchall()
    tumanlar = conn.execute(
        """SELECT t.tuman_id, t.tuman_nomi, v.viloyat_nomi
           FROM tumanlar t JOIN viloyatlar v ON t.viloyat_id=v.viloyat_id
           WHERE t.tuman_nomi LIKE ? ORDER BY t.tuman_nomi LIMIT 8""",
        (pattern,),
    ).fetchall()
    mahallalar = conn.execute(
        """SELECT m.mahalla_id, m.mahalla_nomi, t.tuman_nomi
           FROM mahallalar m
           JOIN tumanlar t ON m.tuman_id = t.tuman_id
           WHERE m.mahalla_nomi LIKE ? ORDER BY m.mahalla_nomi LIMIT 15""",
        (pattern,),
    ).fetchall()
    conn.close()

    qr = any(k in text.lower() for k in ("qoraqalpog", "nukus", "нукус"))

    if not viloyatlar and not tumanlar and not mahallalar and not qr:
        await update.message.reply_text(
            f"🔍 <b>'{text}'</b> bo'yicha hech narsa topilmadi.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Bosh sahifa", callback_data="back_main")
            ]]),
        )
        return

    kb   = []
    matn = f"🔍 <b>'{text}'</b> bo'yicha natijalar:\n"

    if qr:
        matn += "\n🏛️ <b>Viloyatlar:</b>\n  • Qoraqalpog'iston Respublikasi\n"
        kb.append([InlineKeyboardButton(
            "🏛 Qoraqalpog'iston Respublikasi 🔗", url=QORAQALPOGISTON_URL
        )])

    if viloyatlar:
        matn += "\n🏙️ <b>Viloyatlar:</b>\n"
        for r in viloyatlar:
            matn += f"  • {r['viloyat_nomi']}\n"
            kb.append([InlineKeyboardButton(
                f"🏙️ {r['viloyat_nomi']}", callback_data=f"v_{r['viloyat_id']}"
            )])

    if tumanlar:
        matn += "\n🏘️ <b>Tumanlar:</b>\n"
        for r in tumanlar:
            matn += f"  • {r['tuman_nomi']} ({r['viloyat_nomi']})\n"
            kb.append([InlineKeyboardButton(
                f"🏘️ {r['tuman_nomi']} — {r['viloyat_nomi']}",
                callback_data=f"t_{r['tuman_id']}",
            )])

    if mahallalar:
        matn += "\n🏠 <b>Mahallalar:</b>\n"
        for r in mahallalar:
            matn += f"  • {r['mahalla_nomi']} ({r['tuman_nomi']})\n"
            kb.append([InlineKeyboardButton(
                f"🏠 {r['mahalla_nomi']} — {r['tuman_nomi']}",
                callback_data=f"m_{r['mahalla_id']}",
            )])

    kb.append([InlineKeyboardButton("🔙 Bosh sahifa", callback_data="back_main")])
    await update.message.reply_text(
        matn,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


# ============================================================
#  👨‍💼  ADMIN
# ============================================================
async def admin_show_viloyatlar(query) -> None:
    conn = db_connect()
    rows = conn.execute(
        "SELECT viloyat_id, viloyat_nomi FROM viloyatlar ORDER BY viloyat_id"
    ).fetchall()
    conn.close()
    kb = [[InlineKeyboardButton(
        f"🏙️ {r['viloyat_nomi']}", callback_data=f"av_{r['viloyat_id']}"
    )] for r in rows]
    kb.append([InlineKeyboardButton("🔙 Ortga", callback_data="admin_panel")])
    await query.edit_message_text(
        "🏘️ <b>Viloyatni tanlang</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


async def admin_show_tumanlar(query, viloyat_id: int) -> None:
    conn = db_connect()
    vnomi = conn.execute(
        "SELECT viloyat_nomi FROM viloyatlar WHERE viloyat_id=?", (viloyat_id,)
    ).fetchone()["viloyat_nomi"]
    tumanlar = conn.execute(
        "SELECT tuman_id, tuman_nomi FROM tumanlar WHERE viloyat_id=? ORDER BY tuman_nomi",
        (viloyat_id,),
    ).fetchall()
    conn.close()
    kb = [[InlineKeyboardButton(
        f"🏘️ {r['tuman_nomi']}", callback_data=f"at_{r['tuman_id']}"
    )] for r in tumanlar]
    kb.append([InlineKeyboardButton("🔙 Ortga", callback_data="admin_mahallalar")])
    await query.edit_message_text(
        f"🏙️ <b>{vnomi}</b> — tumanni tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


async def admin_mahallalar_list(query, tuman_id: int) -> None:
    conn = db_connect()
    trow = conn.execute(
        "SELECT tuman_nomi, viloyat_id FROM tumanlar WHERE tuman_id=?", (tuman_id,)
    ).fetchone()
    tnomi, viloyat_id = trow["tuman_nomi"], trow["viloyat_id"]
    mahallalar = conn.execute(
        """SELECT m.mahalla_id, m.mahalla_nomi,
                  (SELECT COUNT(*) FROM xodimlar WHERE mahalla_id=m.mahalla_id) AS cnt
           FROM mahallalar m WHERE m.tuman_id=? ORDER BY m.mahalla_nomi""",
        (tuman_id,),
    ).fetchall()
    conn.close()

    kb = []
    for r in mahallalar:
        kb.append([
            InlineKeyboardButton(
                f"🏠 {r['mahalla_nomi']} ({r['cnt']})",
                callback_data=f"am_info_{r['mahalla_id']}",
            ),
            InlineKeyboardButton("✏️", callback_data=f"am_edit_{r['mahalla_id']}"),
            InlineKeyboardButton("🗑️", callback_data=f"am_del_{r['mahalla_id']}"),
        ])
    kb.append([InlineKeyboardButton("➕ Mahalla qo'shish", callback_data=f"add_mahalla_{tuman_id}")])
    kb.append([InlineKeyboardButton("🔙 Ortga", callback_data=f"av_{viloyat_id}")])
    await query.edit_message_text(
        f"🏘️ <b>{tnomi}</b> — mahallalar:\n✏️ tahrirlash  |  🗑️ o'chirish",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


async def admin_delete_confirm(query, mahalla_id: int) -> None:
    conn = db_connect()
    r = conn.execute(
        "SELECT mahalla_nomi, tuman_id FROM mahallalar WHERE mahalla_id=?", (mahalla_id,)
    ).fetchone()
    conn.close()
    await query.edit_message_text(
        f"⚠️ <b>{r['mahalla_nomi']}</b> va barcha xodimlarini o'chirasizmi?",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Ha, o'chirish", callback_data=f"am_del_yes_{mahalla_id}"),
            InlineKeyboardButton("❌ Bekor",         callback_data=f"at_{r['tuman_id']}"),
        ]]),
    )


async def admin_delete_mahalla(query, mahalla_id: int) -> None:
    conn = db_connect()
    r = conn.execute(
        "SELECT mahalla_nomi, tuman_id FROM mahallalar WHERE mahalla_id=?", (mahalla_id,)
    ).fetchone()
    conn.execute("DELETE FROM xodimlar   WHERE mahalla_id=?", (mahalla_id,))
    conn.execute("DELETE FROM mahallalar WHERE mahalla_id=?", (mahalla_id,))
    conn.commit()
    conn.close()
    await query.edit_message_text(
        f"🗑️ <b>{r['mahalla_nomi']}</b> o'chirildi!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Ortga", callback_data=f"at_{r['tuman_id']}")
        ]]),
    )


async def admin_edit_xodimlar(query, mahalla_id: int) -> None:
    conn = db_connect()
    r = conn.execute(
        "SELECT mahalla_nomi, tuman_id FROM mahallalar WHERE mahalla_id=?", (mahalla_id,)
    ).fetchone()
    xodimlar = conn.execute(
        "SELECT xodim_id, position, full_name FROM xodimlar WHERE mahalla_id=? ORDER BY xodim_id",
        (mahalla_id,),
    ).fetchall()
    conn.close()
    kb = []
    for x in xodimlar:
        icon = "✅" if x["full_name"] != "VAKANT" else "❌"
        kb.append([
            InlineKeyboardButton(f"{icon} {x['position'][:24]}", callback_data=f"xs_{x['xodim_id']}"),
            InlineKeyboardButton("🗑️", callback_data=f"xdel_{x['xodim_id']}"),
        ])
    kb.append([InlineKeyboardButton("➕ Yangi xodim qo'shish", callback_data=f"add_xodim_{mahalla_id}")])
    kb.append([InlineKeyboardButton("🔙 Ortga", callback_data=f"at_{r['tuman_id']}")])
    await query.edit_message_text(
        f"✏️ <b>{r['mahalla_nomi']}</b>\n\nXodimni tanlang yoki yangi qo'shing:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb),
    )


async def admin_edit_fields(query, xodim_id: int) -> None:
    conn = db_connect()
    x = conn.execute(
        "SELECT position, full_name, phone, mahalla_id FROM xodimlar WHERE xodim_id=?",
        (xodim_id,),
    ).fetchone()
    conn.close()
    await query.edit_message_text(
        f"💼 <b>{x['position']}</b>\n👤 {x['full_name']}\n📞 {x['phone']}\n\nNimani tahrirlash?",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("👤 F.I.O. tahrirla",  callback_data=f"ef_{xodim_id}_name")],
            [InlineKeyboardButton("📞 Telefon tahrirla", callback_data=f"ef_{xodim_id}_phone")],
            [InlineKeyboardButton("💼 Lavozim tahrirla", callback_data=f"ef_{xodim_id}_position")],
            [InlineKeyboardButton("🔙 Ortga",            callback_data=f"am_edit_{x['mahalla_id']}")],
        ]),
    )


# ============================================================
#  💬  CALLBACK HANDLER
# ============================================================
async def callback_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data
    uid  = query.from_user.id

    if data == "back_main":
        ctx.user_data.clear()
        await query.edit_message_text(
            "🇺🇿 <b>O'zbekiston Respublikasi\nMahalla Xodimlari Boti</b>\n\n"
            "Quyidagi bo'limlardan birini tanlang:",
            parse_mode="HTML",
            reply_markup=main_kb(is_admin(uid)),
        )
    elif data == "viloyatlar":
        await show_viloyatlar(query)
    elif data == "qidirish":
        ctx.user_data["state"] = "qidirish"
        await show_qidirish(query)
    elif data == "statistika":
        await show_statistika(query)
    elif data == "malumot":
        await query.edit_message_text(
            "ℹ️ <b>Bot haqida</b>\n\n"
            "🤖 O'zbekiston Respublikasi mahalla xodimlari ma'lumotlari.\n"
            "📍 Viloyat → Tuman → Mahalla tartibida ko'ring.\n"
            "🏘️ O'zbekiston bo'yicha mahallalar — tashqi bot orqali.\n"
            "🔗 Qoraqalpog'iston — alohida bot orqali ishlaydi.\n"
            "🔍 Qidirish orqali tezda toping.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Ortga", callback_data="back_main")
            ]]),
        )
    elif data.startswith("v_"):
        await show_tumanlar(query, int(data[2:]))
    elif data.startswith("t_") and not data.startswith("tp_"):
        await show_mahallalar(query, int(data[2:]))
    elif data.startswith("m_"):
        await show_xodimlar(query, int(data[2:]))

    elif data == "admin_panel":
        if not is_admin(uid): return
        await query.edit_message_text(
            "👨‍💼 <b>Admin panel</b>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏘️ Mahallalarni boshqarish", callback_data="admin_mahallalar")],
                [InlineKeyboardButton("👥 Xodimlarni tahrirlash",   callback_data="admin_xodimlar")],
                [InlineKeyboardButton("📊 Statistika",              callback_data="statistika")],
                [InlineKeyboardButton("🔙 Bosh sahifa",             callback_data="back_main")],
            ]),
        )
    elif data in ("admin_mahallalar", "admin_xodimlar"):
        if not is_admin(uid): return
        await admin_show_viloyatlar(query)
    elif data.startswith("av_"):
        if not is_admin(uid): return
        await admin_show_tumanlar(query, int(data[3:]))
    elif data.startswith("at_"):
        if not is_admin(uid): return
        await admin_mahallalar_list(query, int(data[3:]))
    elif data.startswith("am_info_"):
        if not is_admin(uid): return
        await admin_edit_xodimlar(query, int(data[8:]))
    elif data.startswith("am_del_yes_"):
        if not is_admin(uid): return
        await admin_delete_mahalla(query, int(data[11:]))
    elif data.startswith("am_del_"):
        if not is_admin(uid): return
        await admin_delete_confirm(query, int(data[7:]))
    elif data.startswith("am_edit_"):
        if not is_admin(uid): return
        await admin_edit_xodimlar(query, int(data[8:]))

    elif data.startswith("add_mahalla_"):
        if not is_admin(uid): return
        tuman_id = int(data[12:])
        ctx.user_data["state"]                = "wait_mahalla_nomi"
        ctx.user_data["add_mahalla_tuman_id"] = tuman_id
        conn  = db_connect()
        tnomi = conn.execute(
            "SELECT tuman_nomi FROM tumanlar WHERE tuman_id=?", (tuman_id,)
        ).fetchone()["tuman_nomi"]
        conn.close()
        await query.edit_message_text(
            f"➕ <b>{tnomi}</b> tumaniga yangi mahalla\n\n📝 Mahalla nomini kiriting:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("❌ Bekor", callback_data=f"at_{tuman_id}")
            ]]),
        )

    elif data.startswith("add_xodim_"):
        if not is_admin(uid): return
        mahalla_id = int(data[10:])
        ctx.user_data["state"]                = "wait_xodim_position"
        ctx.user_data["add_xodim_mahalla_id"] = mahalla_id
        conn  = db_connect()
        mnomi = conn.execute(
            "SELECT mahalla_nomi FROM mahallalar WHERE mahalla_id=?", (mahalla_id,)
        ).fetchone()["mahalla_nomi"]
        conn.close()
        await query.edit_message_text(
            f"➕ <b>{mnomi}</b> — yangi xodim\n\n💼 Lavozimni kiriting:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("❌ Bekor", callback_data=f"am_edit_{mahalla_id}")
            ]]),
        )

    elif data.startswith("xdel_yes_"):
        if not is_admin(uid): return
        xodim_id = int(data[9:])
        conn = db_connect()
        mid  = conn.execute(
            "SELECT mahalla_id FROM xodimlar WHERE xodim_id=?", (xodim_id,)
        ).fetchone()[0]
        conn.execute("DELETE FROM xodimlar WHERE xodim_id=?", (xodim_id,))
        conn.commit()
        conn.close()
        await query.edit_message_text(
            "🗑️ Xodim o'chirildi!",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Mahallaga qaytish", callback_data=f"am_edit_{mid}")
            ]]),
        )
    elif data.startswith("xdel_"):
        if not is_admin(uid): return
        xodim_id = int(data[5:])
        conn = db_connect()
        x = conn.execute(
            "SELECT position, full_name, mahalla_id FROM xodimlar WHERE xodim_id=?",
            (xodim_id,),
        ).fetchone()
        conn.close()
        if x:
            await query.edit_message_text(
                f"⚠️ <b>{x['position']}</b>\n👤 {x['full_name']}\n\nO'chirasizmi?",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("✅ Ha",   callback_data=f"xdel_yes_{xodim_id}"),
                    InlineKeyboardButton("❌ Bekor", callback_data=f"am_edit_{x['mahalla_id']}"),
                ]]),
            )

    elif data.startswith("xs_"):
        if not is_admin(uid): return
        await admin_edit_fields(query, int(data[3:]))
    elif data.startswith("ef_"):
        if not is_admin(uid): return
        parts    = data.split("_", 2)
        xodim_id = int(parts[1])
        field    = parts[2]
        ctx.user_data["state"]         = f"edit_xodim_{field}"
        ctx.user_data["edit_xodim_id"] = xodim_id
        hints = {
            "name":     "👤 Yangi F.I.O. ni kiriting:",
            "phone":    "📞 Yangi telefon raqamini kiriting:",
            "position": "💼 Yangi lavozimni kiriting:",
        }
        await query.edit_message_text(hints.get(field, "Yangi qiymatni kiriting:"))


# ============================================================
#  ✏️  MATN HANDLER
# ============================================================
async def text_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    uid   = update.effective_user.id
    state = ctx.user_data.get("state", "")
    text  = update.message.text.strip()

    if state == "qidirish" or not is_admin(uid):
        await do_search(update, text)
        return

    if state == "wait_mahalla_nomi":
        tuman_id    = ctx.user_data["add_mahalla_tuman_id"]
        DEFAULT_POS = ["Mahalla raisi", "Profilaktika inspektori","Hokim yordamchisi", "Xotin-qizlar faoli",
                       "Yoshlar yetakchisi", "Ijtimoiy xodim","Soliq xodimi"]
        conn = db_connect()
        conn.execute("INSERT INTO mahallalar (mahalla_nomi, tuman_id) VALUES (?,?)", (text, tuman_id))
        mahalla_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        for pos in DEFAULT_POS:
            conn.execute(
                "INSERT INTO xodimlar (mahalla_id, position, full_name, phone) VALUES (?,?,?,?)",
                (mahalla_id, pos, "VAKANT", "-"),
            )
        conn.commit()
        conn.close()
        ctx.user_data.clear()
        await update.message.reply_text(
            f"✅ <b>'{text}'</b> mahallasi qo'shildi!\n👥 {len(DEFAULT_POS)} ta VAKANT lavozim yaratildi.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("📋 Xodimlarni to'ldirish", callback_data=f"am_edit_{mahalla_id}"),
                InlineKeyboardButton("🔙 Mahallalar",            callback_data=f"at_{tuman_id}"),
            ]]),
        )
        return

    if state == "wait_xodim_position":
        ctx.user_data["new_xodim_position"] = text
        ctx.user_data["state"]              = "wait_xodim_name"
        await update.message.reply_text(
            f"💼 Lavozim: <b>{text}</b>\n\n👤 F.I.O. ni kiriting:", parse_mode="HTML"
        )
        return

    if state == "wait_xodim_name":
        ctx.user_data["new_xodim_name"] = text
        ctx.user_data["state"]          = "wait_xodim_phone"
        await update.message.reply_text(
            f"👤 F.I.O.: <b>{text}</b>\n\n📞 Telefon raqamini kiriting:", parse_mode="HTML"
        )
        return

    if state == "wait_xodim_phone":
        mahalla_id = ctx.user_data["add_xodim_mahalla_id"]
        pos        = ctx.user_data["new_xodim_position"]
        name       = ctx.user_data["new_xodim_name"]
        conn = db_connect()
        conn.execute(
            "INSERT INTO xodimlar (mahalla_id, position, full_name, phone) VALUES (?,?,?,?)",
            (mahalla_id, pos, name, text),
        )
        conn.commit()
        conn.close()
        ctx.user_data.clear()
        await update.message.reply_text(
            f"✅ <b>Xodim qo'shildi!</b>\n\n💼 {pos}\n👤 {name}\n📞 {text}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Xodimlar ro'yxati", callback_data=f"am_edit_{mahalla_id}")
            ]]),
        )
        return

    if state.startswith("edit_xodim_"):
        field    = state.replace("edit_xodim_", "")
        xodim_id = ctx.user_data["edit_xodim_id"]
        col      = {"name": "full_name", "phone": "phone", "position": "position"}.get(field)
        conn     = db_connect()
        if col:
            conn.execute(f"UPDATE xodimlar SET {col}=? WHERE xodim_id=?", (text, xodim_id))
            conn.commit()
        x = conn.execute(
            "SELECT position, full_name, phone, mahalla_id FROM xodimlar WHERE xodim_id=?",
            (xodim_id,),
        ).fetchone()
        conn.close()
        ctx.user_data.clear()
        await update.message.reply_text(
            f"✅ <b>Saqlandi!</b>\n\n💼 {x['position']}\n👤 {x['full_name']}\n📞 {x['phone']}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Davom etish", callback_data=f"am_edit_{x['mahalla_id']}")
            ]]),
        )
        return

    await do_search(update, text)


# ============================================================
#  🚀  ISHGA TUSHIRISH
# ============================================================
def main() -> None:
    setup_db()
    print("🔄 Bot ishga tushirilmoqda...")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_cmd))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    print("✅ Bot tayyor! /start yuboring.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
