import sqlite3
import warnings
import os
import json
import asyncio
import sys
from datetime import datetime

# Python 3.12 da event loop xatosini hal qilish
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters
)

# Warning'larni yashirish
warnings.filterwarnings("ignore", message="pkg_resources is deprecated")

# Bot TOKEN
TOKEN = os.getenv('BOT_TOKEN', '8531623973:AAEt29DJh4FOCPc6ELVNyT_12dZtCxhC-KI')

# ============================================
# ADMIN SOZLAMALARI
# ============================================
# Admin bo'lish uchun Telegram ID
ADMIN_IDS = [
    5541062534,
    987654321  # Boshqa adminlar bo'lsa qo'shing
]

# ============================================
# NAVBAT MEXANIZMI - SERVER QAYTA ISHGA TUSHGANDA AMALLARNI ESLAB QOLISH
# ============================================

PENDING_ACTIONS_FILE = 'pending_actions.json'


def load_pending_actions():
    """Kutilayotgan amallarni yuklash"""
    try:
        with open(PENDING_ACTIONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except Exception as e:
        print(f"❌ Pending actions yuklashda xato: {e}")
        return []


# ============================================
# ADMIN FUNKSIYALARI
# ============================================

def is_admin(user_id):
    """Foydalanuvchi admin ekanini tekshirish"""
    return user_id in ADMIN_IDS


async def admin_menu(update, context):
    """/admin - Admin menyusi"""
    user_id = update.effective_user.id

    if not is_admin(user_id):
        await update.message.reply_text(
            "❌ *Afsuski, siz admin emassiz!*\n\n"
            "Faqat admin panelga kirishingiz mumkin.",
            parse_mode="Markdown"
        )
        return

    keyboard = [
        [InlineKeyboardButton("📊 Mahallalarni boshqarish", callback_data="admin_manage_mahalla")],
        [InlineKeyboardButton("✏️ Xodimlari tahrirlash", callback_data="admin_edit_staff")],
        [InlineKeyboardButton("🔙 Orqaga", callback_data="admin_back")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "👨‍💼 *ADMIN PANELI*\n\n"
        "Quyidagi amallardan birini tanlang:",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )


async def admin_manage_mahalla(update, context, lang="uz"):
    """Admin - Mahallalarni boshqarish"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT tuman_nomi, tuman_kodi FROM tumanlar ORDER BY tuman_nomi")
        tumanlar = cursor.fetchall()
    except Exception as e:
        print(f"❌ Tumanlar olishda xato: {e}")
        tumanlar = []
    finally:
        conn.close()

    text = "🏘️ *Mahallalarni boshqarish*\n\n📍 O'z tumaningizni tanlang:"

    keyboard = []
    for i in range(0, len(tumanlar), 2):
        row = []
        for j in range(2):
            if i + j < len(tumanlar):
                tuman_nomi, tuman_kodi = tumanlar[i + j]
                row.append(InlineKeyboardButton(
                    f"📍 {tuman_nomi}",
                    callback_data=f"admin_tuman_{tuman_kodi}"
                ))
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton("🔙 Orqaga", callback_data="admin_back_main")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"❌ Xato: {e}")


async def admin_show_mahallalar_with_count(update, context, tuman_kodi):
    """Admin - Mahallalar ro'yxati xodim soni bilan"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT m.mahalla_id, m.mahalla_nomi, t.tuman_nomi,
                   COUNT(DISTINCT CASE WHEN x.full_name != 'VAKANT' THEN x.xodim_id END) as band_xodimlar,
                   COUNT(DISTINCT x.xodim_id) as jami_xodimlar
            FROM mahallalar m
            JOIN tumanlar t ON m.tuman_id = t.tuman_id
            LEFT JOIN xodimlar x ON m.mahalla_id = x.mahalla_id
            WHERE t.tuman_kodi = ?
            GROUP BY m.mahalla_id
            ORDER BY m.mahalla_nomi
        ''', (tuman_kodi,))
        result = cursor.fetchall()

        if result:
            mahallalar = result
            tuman_nomi = result[0][2]
        else:
            mahallalar = []
            tuman_nomi = "Noma'lum tuman"
    except Exception as e:
        print(f"❌ Mahallalar olishda xato: {e}")
        mahallalar = []
        tuman_nomi = "Xato"
    finally:
        conn.close()

    text = f"🏘️ *{tuman_nomi}*\n\n📍 Mahallalar ro'yxati:\n\n"

    keyboard = []
    for mahalla_id, mahalla_nomi, _, band_xodimlar, jami_xodimlar in mahallalar:
        text += f"📊 *{mahalla_nomi}*\n   👥 {band_xodimlar}/{jami_xodimlar} xodim\n\n"

        keyboard.append([
            InlineKeyboardButton(f"✏️ {mahalla_nomi[:25]}", callback_data=f"admin_edit_mahalla_{mahalla_id}"),
            InlineKeyboardButton(f"🗑️ O'chirish", callback_data=f"admin_delete_mahalla_{mahalla_id}")
        ])

    keyboard.append([InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Xato: {e}")


async def admin_delete_mahalla_confirm(update, context, mahalla_id):
    """Mahallani o'chirishni tasdiqlash"""
    query = update.callback_query

    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT m.mahalla_nomi, m.tuman_id,
                   COUNT(DISTINCT x.xodim_id) as jami_xodimlar,
                   COUNT(DISTINCT CASE WHEN x.full_name != 'VAKANT' THEN x.xodim_id END) as band_xodimlar
            FROM mahallalar m
            LEFT JOIN xodimlar x ON m.mahalla_id = x.mahalla_id
            WHERE m.mahalla_id = ?
            GROUP BY m.mahalla_id
        """, (mahalla_id,))
        result = cursor.fetchone()

        if result:
            mahalla_nomi, tuman_id, jami_xodimlar, band_xodimlar = result

            text = (
                f"⚠️ *OGOHLANTIRISH*\n\n"
                f"Siz haqiqatdan ham *'{mahalla_nomi}'* ni o'chirisizmi?\n\n"
                f"📊 *Mahalla ma'lumotlari:*\n"
                f"👥 Jami xodimlar: {jami_xodimlar} ta\n"
                f"✅ Band: {band_xodimlar} ta\n"
                f"❌ Bo'sh: {jami_xodimlar - band_xodimlar} ta\n\n"
                f"⚠️ *Bu amal qaytarib bo'lmaydi!*\n\n"
                f"Mahalla va uning *barcha {jami_xodimlar} ta xodimlari* database'dan butunlay o'chirib tashlanadi!"
            )

            keyboard = [
                [
                    InlineKeyboardButton("✅ Ha, o'chirish", callback_data=f"admin_delete_confirm_{mahalla_id}"),
                    InlineKeyboardButton("❌ Bekor qilish", callback_data=f"admin_cancel_delete_{mahalla_id}")
                ]
            ]
        else:
            text = "❌ Mahalla topilmadi!"
            keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")]]
    except Exception as e:
        print(f"❌ Xato: {e}")
        text = "❌ Xatolik yuz berdi!"
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")]]
    finally:
        conn.close()

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"❌ Xato: {e}")


async def admin_delete_mahalla_execute(update, context, mahalla_id):
    """Mahallani va uning barcha xodimlarini database'dan o'chirish"""
    query = update.callback_query

    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        # Mahalla ma'lumotlarini olish
        cursor.execute("""
            SELECT m.mahalla_nomi, t.tuman_nomi, t.tuman_kodi,
                   COUNT(DISTINCT x.xodim_id) as xodim_soni
            FROM mahallalar m
            JOIN tumanlar t ON m.tuman_id = t.tuman_id
            LEFT JOIN xodimlar x ON m.mahalla_id = x.mahalla_id
            WHERE m.mahalla_id = ?
            GROUP BY m.mahalla_id
        """, (mahalla_id,))
        result = cursor.fetchone()

        if not result:
            await query.edit_message_text(
                "❌ Mahalla topilmadi!",
                parse_mode="Markdown"
            )
            return

        mahalla_nomi, tuman_nomi, tuman_kodi, xodim_soni = result

        # 1. Avval xodimlarni o'chirish
        cursor.execute("DELETE FROM xodimlar WHERE mahalla_id = ?", (mahalla_id,))
        deleted_xodimlar = cursor.rowcount

        # 2. Keyin mahallani o'chirish
        cursor.execute("DELETE FROM mahallalar WHERE mahalla_id = ?", (mahalla_id,))
        deleted_mahalla = cursor.rowcount

        conn.commit()

        # Muvaffaqiyatli xabar
        text = (
            f"✅ *O'chirish muvaffaqiyatli amalga oshirildi!*\n\n"
            f"🏘️ *Mahalla:* {mahalla_nomi}\n"
            f"📍 *Tuman:* {tuman_nomi}\n"
            f"👥 *O'chirilgan xodimlar:* {deleted_xodimlar} ta\n\n"
            f"✅ Mahalla database'dan butunlay o'chirildi!"
        )

        keyboard = [
            [InlineKeyboardButton("🔙 Mahallalar ro'yxatiga qaytish", callback_data=f"admin_tuman_{tuman_kodi}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

        print(f"✅ Admin {query.from_user.id} tomonidan '{mahalla_nomi}' va {deleted_xodimlar} ta xodimi o'chirildi")

    except Exception as e:
        print(f"❌ Mahallani o'chirishda xato: {e}")
        conn.rollback()

        await query.edit_message_text(
            f"❌ *Xatolik yuz berdi!*\n\n"
            f"Mahallani o'chirishda muammo: {str(e)}\n\n"
            f"Iltimos, qaytadan urinib ko'ring.",
            parse_mode="Markdown"
        )
    finally:
        conn.close()


async def admin_edit_mahalla_staff(update, context, mahalla_id):
    """Admin - Mahalla xodimlari tahrirlash"""
    query = update.callback_query

    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT m.mahalla_nomi, x.xodim_id, x.position, x.full_name, x.phone
            FROM mahallalar m
            LEFT JOIN xodimlar x ON m.mahalla_id = x.mahalla_id
            WHERE m.mahalla_id = ?
            ORDER BY x.position
        ''', (mahalla_id,))
        result = cursor.fetchall()

        if not result:
            text = "❌ Mahalla topilmadi!"
            keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")]]
        else:
            mahalla_nomi = result[0][0]
            text = f"✏️ *{mahalla_nomi} - Xodimlari Tahrirlash*\n\n"
            text += "O'zgartirmoqchi bo'lgan xodimni tanlang:\n\n"

            keyboard = []
            for row in result:
                mahalla_name, xodim_id, position, full_name, phone = row
                if xodim_id:
                    button_text = f"{position}\n👤 {full_name}"
                    keyboard.append([InlineKeyboardButton(
                        button_text,
                        callback_data=f"admin_edit_xodim_{xodim_id}_{mahalla_id}"
                    )])

            keyboard.append([InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")])
    except Exception as e:
        print(f"❌ Xato: {e}")
        text = "❌ Xatolik yuz berdi!"
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")]]
    finally:
        conn.close()

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"❌ Xato: {e}")


async def admin_edit_xodim_details(update, context, xodim_id, mahalla_id):
    """Xodim ma'lumotlarini tahrirlash oynasi"""
    query = update.callback_query

    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT position, full_name, phone, m.mahalla_nomi
            FROM xodimlar x
            JOIN mahallalar m ON x.mahalla_id = m.mahalla_id
            WHERE x.xodim_id = ?
        ''', (xodim_id,))
        result = cursor.fetchone()

        if result:
            position, full_name, phone, mahalla_nomi = result

            text = (
                f"✏️ *{mahalla_nomi}*\n"
                f"📍 *{position}*\n\n"
                f"Tahrirlash:\n\n"
                f"👤 *F.I.O:* {full_name}\n"
                f"📞 *Telefon:* {phone}"
            )

            keyboard = [
                [InlineKeyboardButton("👤 F.I.O tahrirla", callback_data=f"admin_change_name_{xodim_id}_{mahalla_id}")],
                [InlineKeyboardButton("📞 Telefon tahrirla",
                                      callback_data=f"admin_change_phone_{xodim_id}_{mahalla_id}")],
                [InlineKeyboardButton("🔙 Orqaga", callback_data=f"admin_edit_mahalla_{mahalla_id}")]
            ]
        else:
            text = "❌ Xodim topilmadi!"
            keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")]]
    except Exception as e:
        print(f"❌ Xato: {e}")
        text = "❌ Xatolik yuz berdi!"
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="admin_manage_mahalla")]]
    finally:
        conn.close()

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"❌ Xato: {e}")


async def admin_input_handler(update, context):
    """Admin kiritishlarni qabul qilish (F.I.O, telefon)"""
    user_id = update.effective_user.id

    if not is_admin(user_id):
        return

    text = update.message.text

    # Kontekstdan tahrirlash turini o'qish
    if 'edit_type' not in context.user_data:
        return

    edit_type = context.user_data.get('edit_type')
    xodim_id = context.user_data.get('xodim_id')
    mahalla_id = context.user_data.get('mahalla_id')

    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        if edit_type == 'name':
            cursor.execute("UPDATE xodimlar SET full_name = ? WHERE xodim_id = ?", (text, xodim_id))
            conn.commit()

            await update.message.reply_text(
                f"✅ *F.I.O muvaffaqiyatli o'zgartirildi!*\n\n"
                f"Yangi ismi: {text}",
                parse_mode="Markdown"
            )

        elif edit_type == 'phone':
            cursor.execute("UPDATE xodimlar SET phone = ? WHERE xodim_id = ?", (text, xodim_id))
            conn.commit()

            await update.message.reply_text(
                f"✅ *Telefon raqami muvaffaqiyatli o'zgartirildi!*\n\n"
                f"Yangi raqami: {text}",
                parse_mode="Markdown"
            )

        # Kontekst ma'lumotlarini tozalash
        context.user_data.pop('edit_type', None)
        context.user_data.pop('xodim_id', None)
        context.user_data.pop('mahalla_id', None)

    except Exception as e:
        print(f"❌ Tahrirlashda xato: {e}")
        await update.message.reply_text(
            f"❌ Xatolik yuz berdi: {e}",
            parse_mode="Markdown"
        )
        conn.rollback()
    finally:
        conn.close()


def save_pending_action(user_id, action_type, data):
    """Yangi amalni navbatga qo'shish"""
    try:
        actions = load_pending_actions()

        # Eski amallarni o'chirish (faqat oxirgi amalini saqlash)
        actions = [a for a in actions if a['user_id'] != user_id or a['action_type'] != action_type]

        actions.append({
            'user_id': user_id,
            'action_type': action_type,
            'data': data,
            'timestamp': datetime.now().isoformat()
        })

        with open(PENDING_ACTIONS_FILE, 'w', encoding='utf-8') as f:
            json.dump(actions, f, ensure_ascii=False, indent=2)

        print(f"✅ Amal navbatga qo'shildi: {action_type} for user {user_id}")
    except Exception as e:
        print(f"❌ Amalni saqlashda xato: {e}")


def clear_pending_actions():
    """Barcha navbatdagi amallarni o'chirish"""
    try:
        with open(PENDING_ACTIONS_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f)
        print("✅ Navbat tozalandi")
    except Exception as e:
        print(f"❌ Navbatni tozalashda xato: {e}")


async def send_main_menu_to_user(app, user_id, lang="uz"):
    """Foydalanuvchiga asosiy menyuni yuborish"""
    try:
        if lang == "uz":
            text = (
                "✅ *Bot qayta ishga tushdi!*\n\n"
                "🏛️ *Qoraqalpoğiston Respublikasi*\n"
                "*Mahalla xodimlari ma'lumot tizimi*\n\n"
                "Quyidagi bo'limlardan birini tanlang:"
            )
            buttons = [
                [InlineKeyboardButton("📰 So'nggi yangiliklar", callback_data="news_uz")],
                [InlineKeyboardButton("📊 Statistika", callback_data="stats_uz")],
                [InlineKeyboardButton("🏘️ Mening mahallam", callback_data="mahalla_uz")],
                [InlineKeyboardButton("🎓 NDTU Test Botiga o'tish", url="https://t.me/NDTUS_bot")],
            ]
        else:
            text = (
                "✅ *Бот перезапущен!*\n\n"
                "🏛️ *Республика Каракалпакстан*\n"
                "*Информационная система сотрудников махалли*\n\n"
                "Выберите раздел:"
            )
            buttons = [
                [InlineKeyboardButton("📰 Последние новости", callback_data="news_ru")],
                [InlineKeyboardButton("📊 Статистика", callback_data="stats_ru")],
                [InlineKeyboardButton("🏘️ Моя махалля", callback_data="mahalla_ru")],
                [InlineKeyboardButton("🎓 Перейти в NDTU Test Bot", url="https://t.me/NDTUS_bot")],
            ]

        reply_markup = InlineKeyboardMarkup(buttons)
        await app.bot.send_message(
            chat_id=user_id,
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"❌ Foydalanuvchiga xabar yuborishda xato (user {user_id}): {e}")


async def send_mahalla_list_to_user(app, user_id, tuman_kodi, lang="uz"):
    """Foydalanuvchiga mahallalar ro'yxatini yuborish"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT m.mahalla_nomi, t.tuman_nomi
            FROM mahallalar m
            JOIN tumanlar t ON m.tuman_id = t.tuman_id
            WHERE t.tuman_kodi = ?
            ORDER BY m.mahalla_nomi
        ''', (tuman_kodi,))
        result = cursor.fetchall()

        if result:
            mahallalar = [row[0] for row in result]
            tuman_nomi = result[0][1]
        else:
            mahallalar = []
            tuman_nomi = "Noma'lum tuman"

    except Exception as e:
        print(f"❌ Mahallalar ro'yxatini olishda xato: {e}")
        mahallalar = []
        tuman_nomi = "Xato"
    finally:
        conn.close()

    if lang == "uz":
        text = f"🏘️ *{tuman_nomi}*\n\n📍 Mahallalar ro'yxati:\nKerakli mahallani tanlang:"
        back_text = "🔙 Orqaga"
    else:
        text = f"🏘️ *{tuman_nomi}*\n\n📍 Список махаллей:\nВыберите нужную махаллю:"
        back_text = "🔙 Назад"

    keyboard = []
    for i in range(0, len(mahallalar), 2):
        row = []
        if i < len(mahallalar):
            row.append(InlineKeyboardButton(
                f"🏘{mahallalar[i]}",
                callback_data=f"mahalla_detail_{lang}_{tuman_kodi}_{i}"
            ))
        if i + 1 < len(mahallalar):
            row.append(InlineKeyboardButton(
                f"🏘{mahallalar[i + 1]}",
                callback_data=f"mahalla_detail_{lang}_{tuman_kodi}_{i + 1}"
            ))
        keyboard.append(row)

    main_back_data = "mahalla_uz" if lang == "uz" else "mahalla_ru"
    keyboard.append([InlineKeyboardButton(back_text, callback_data=main_back_data)])

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await app.bot.send_message(
            chat_id=user_id,
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"❌ Foydalanuvchiga mahallalar yuborishda xato (user {user_id}): {e}")


async def send_mahalla_details_to_user(app, user_id, tuman_kodi, lang, mahalla_index):
    """Foydalanuvchiga mahalla detallarini yuborish"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT m.mahalla_nomi, m.mahalla_id, t.tuman_nomi
            FROM mahallalar m
            JOIN tumanlar t ON m.tuman_id = t.tuman_id
            WHERE t.tuman_kodi = ?
            ORDER BY m.mahalla_nomi
        ''', (tuman_kodi,))
        mahallalar = cursor.fetchall()

        if mahalla_index >= len(mahallalar):
            selected_mahalla = "Noma'lum mahalla"
            mahalla_id = None
            tuman_nomi = "Noma'lum tuman"
        else:
            selected_mahalla, mahalla_id, tuman_nomi = mahallalar[mahalla_index]

        positions_order = [
            "Mahalla raisi",
            "Profilaktika inspektori",
            "Xotin-qizlar faoli",
            "Xokim yordamchisi",
            "Yoshlar yetakchisi",
            "Ijtimoiy xodimi",
            "Soliq xodimi"
        ]

        xodimlar = []
        if mahalla_id:
            for pos in positions_order:
                cursor.execute('''
                    SELECT position, full_name, phone
                    FROM xodimlar
                    WHERE mahalla_id = ? AND position = ?
                ''', (mahalla_id, pos))
                row = cursor.fetchone()
                if row:
                    xodimlar.append(row)
                else:
                    xodimlar.append((pos, "VAKANT", "VAKANT"))
        else:
            xodimlar = []

    except Exception as e:
        print(f"❌ Mahalla detallarini olishda xato: {e}")
        selected_mahalla = "Xato"
        tuman_nomi = "Xato"
        xodimlar = []
    finally:
        conn.close()

    emoji_list = ["👨‍💼", "👮‍♂️", "👩‍💼", "🏛️", "👨‍🎓", "📋", "💰"]

    if lang == "uz":
        text_lines = [
            f"🏘️ *{selected_mahalla}*",
            f"📍 *{tuman_nomi}*",
            "",
            "*Mahalla xodimlari:*",
            ""
        ]
    else:
        text_lines = [
            f"🏘️ *{selected_mahalla}*",
            f"📍 *{tuman_nomi}*",
            "",
            "*Сотрудники махалли:*",
            ""
        ]

    for idx, xodim in enumerate(xodimlar):
        position, full_name, phone = xodim
        emoji = emoji_list[idx % len(emoji_list)]

        text_lines.append(f"{emoji} *{position}:*")
        text_lines.append(f"👤 {full_name}")

        if phone != "VAKANT":
            clean_phone = "".join(filter(str.isdigit, phone))
            if len(clean_phone) == 9:
                formatted_phone = "+998" + clean_phone
            elif len(clean_phone) == 12 and clean_phone.startswith("998"):
                formatted_phone = "+" + clean_phone
            else:
                formatted_phone = phone

            text_lines.append(f"📞 [{formatted_phone}](tel:{formatted_phone.replace('+', '')})")
        else:
            text_lines.append("📞 *VAKANT*")

        text_lines.append("")

    text = "\n".join(text_lines).strip()

    if lang == "uz":
        back_text = "🔄 Boshqa mahalla"
        main_text = "🔙 Tumanlar ro'yxati"
        district_data = f"tuman_{lang}_{tuman_kodi}"
        main_data = "mahalla_uz"
    else:
        back_text = "🔄 Другая махалля"
        main_text = "🔙 Список районов"
        district_data = f"tuman_{lang}_{tuman_kodi}"
        main_data = "mahalla_ru"

    keyboard = [
        [InlineKeyboardButton(back_text, callback_data=district_data)],
        [InlineKeyboardButton(main_text, callback_data=main_data)]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await app.bot.send_message(
            chat_id=user_id,
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown",
            disable_web_page_preview=True
        )
    except Exception as e:
        print(f"❌ Foydalanuvchiga mahalla detallari yuborishda xato (user {user_id}): {e}")


async def process_pending_actions(app):
    """Bot qayta ishga tushganda kutilayotgan amallarni qayta ishlash"""
    actions = load_pending_actions()
    if not actions:
        print("ℹ️ Qayta ishlash uchun kutilayotgan amallar yo'q")
        return

    print(f"🔄 {len(actions)} ta amal qayta ishlanmoqda...")

    for action in actions:
        try:
            user_id = action['user_id']
            action_type = action['action_type']
            data = action['data']

            # Har bir amal turini qayta ishlash
            if action_type == 'language_selection':
                lang = data.get('lang')
                await send_main_menu_to_user(app, user_id, lang)

            elif action_type == 'mahalla_request':
                tuman_kodi = data.get('tuman_kodi')
                lang = data.get('lang')
                await send_mahalla_list_to_user(app, user_id, tuman_kodi, lang)

            elif action_type == 'mahalla_details':
                tuman_kodi = data.get('tuman_kodi')
                lang = data.get('lang')
                mahalla_index = data.get('mahalla_index')
                await send_mahalla_details_to_user(app, user_id, tuman_kodi, lang, mahalla_index)

            print(f"✅ Amal bajarildi: {action_type} for user {user_id}")

        except Exception as e:
            print(f"❌ Amalni qayta ishlashda xato: {e}")
            continue

    # Barcha amallar bajarilgandan keyin navbatni tozalash
    clear_pending_actions()


def init_db():
    """Ma'lumotlar bazasini yaratish va sozlash (bir martalik)"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        # Jadvallarni yaratish
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tumanlar (
                tuman_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tuman_nomi TEXT NOT NULL UNIQUE,
                tuman_kodi TEXT NOT NULL UNIQUE
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mahallalar (
                mahalla_id INTEGER PRIMARY KEY AUTOINCREMENT,
                mahalla_nomi TEXT NOT NULL,
                tuman_id INTEGER NOT NULL,
                sektor INTEGER,
                FOREIGN KEY (tuman_id) REFERENCES tumanlar(tuman_id),
                UNIQUE(mahalla_nomi, tuman_id, sektor)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS xodimlar (
                xodim_id INTEGER PRIMARY KEY AUTOINCREMENT,
                mahalla_id INTEGER NOT NULL,
                position TEXT NOT NULL,
                full_name TEXT NOT NULL DEFAULT 'VAKANT',
                phone TEXT NOT NULL DEFAULT 'VAKANT',
                FOREIGN KEY (mahalla_id) REFERENCES mahallalar(mahalla_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS foydalanuvchilar (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT,
                username TEXT,
                phone TEXT DEFAULT 'YASHIRIN',
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 17 ta tuman qo'shish
        tumanlar_list = [
            ("Nukus shaxar", "nukus_shahar"),
            ("Beruniy tumani", "beruniy"),
            ("Amudaryo tumani", "amudaryo"),
            ("Bo'zatov tumani", "bozatov"),
            ("Kegeyli tumani", "kegeyli"),
            ("Qanli ko'l tumani", "qanli_kol"),
            ("Qarao'zek tumani", "qaraozek"),
            ("Qo'ng'irot tumani", "qongirot"),
            ("Mo'ynoq tumani", "moynoq"),
            ("Nukus tumani", "nukus_tuman"),
            ("Taxiyatash tumani", "taxiyatash"),
            ("Taxtako'pir tumani", "taxtakopir"),
            ("To'rtko'l tumani", "tortkol"),
            ("Xo'jayli tumani", "xojayli"),
            ("Shimbay tumani", "shimbay"),
            ("Shomanay tumani", "shomanay"),
            ("Ellikqal'a tumani", "ellikqala")
        ]

        cursor.executemany(
            "INSERT OR IGNORE INTO tumanlar (tuman_nomi, tuman_kodi) VALUES (?, ?)",
            tumanlar_list
        )

        # Namuna mahallalar
        sample_mahallalar = [
            ("Botanika MFY", 1, 1), ("Hawa joli MFY", 1, 1), ("Aydin jol MFY", 1, 1),
            ("Shimbay shayxana MFY", 1, 2), ("Xalqlar dostlig'i MFY", 1, 2), ("Shig'is MFY", 1, 2),
        ]

        for mahalla_nomi, tuman_id, sektor in sample_mahallalar:
            cursor.execute('''
                INSERT OR IGNORE INTO mahallalar (mahalla_nomi, tuman_id, sektor)
                VALUES (?, ?, ?)
            ''', (mahalla_nomi, tuman_id, sektor))

        print("✅ Namuna mahallalar bazaga qo'shildi (dublikatlarni oldini olindi).")

        # Xodim pozitsiyalari
        positions = [
            "Mahalla raisi",
            "Profilaktika inspektori",
            "Xotin-qizlar faoli",
            "Xokim yordamchisi",
            "Yoshlar yetakchisi",
            "Ijtimoiy xodimi",
            "Soliq xodimi"
        ]

        cursor.execute("SELECT COUNT(*) FROM xodimlar")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT mahalla_id FROM mahallalar")
            mahalla_ids = [row[0] for row in cursor.fetchall()]
            for mahalla_id in mahalla_ids:
                for position in positions:
                    cursor.execute('''
                        INSERT INTO xodimlar (mahalla_id, position, full_name, phone)
                        VALUES (?, ?, ?, ?)
                    ''', (mahalla_id, position, "VAKANT", "VAKANT"))
            print(f"✅ {len(mahalla_ids)} ta mahallaga xodimlar uchun joylar yaratildi.")

        conn.commit()

    except Exception as e:
        print(f"❌ Ma'lumotlar bazasi xatoligi: {e}")
        conn.rollback()
    finally:
        conn.close()


async def save_or_update_user(update, context):
    """Foydalanuvchini bazaga saqlash yoki yangilash"""
    user = update.effective_user
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT phone FROM foydalanuvchilar WHERE user_id = ?", (user.id,))
        result = cursor.fetchone()

        if result:
            phone = result[0]
            if phone == "YASHIRIN":
                return False
            else:
                cursor.execute('''
                    UPDATE foydalanuvchilar
                    SET last_seen = CURRENT_TIMESTAMP, full_name = ?, username = ?
                    WHERE user_id = ?
                ''', (user.full_name, user.username or "N/A", user.id))
                conn.commit()
                return True
        else:
            cursor.execute('''
                INSERT INTO foydalanuvchilar (user_id, full_name, username, phone)
                VALUES (?, ?, ?, ?)
            ''', (user.id, user.full_name, user.username or "N/A", "YASHIRIN"))
            conn.commit()
            print(f"🆕 Yangi foydalanuvchi: {user.full_name} ({user.id})")
            return False

    except Exception as e:
        print(f"❌ Foydalanuvchi saqlashda xato: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


async def ask_contact(update, context):
    """Foydalanuvchiga kontakt so'rash"""
    button = KeyboardButton("📞 Telefon raqamni yuborish", request_contact=True)
    keyboard = ReplyKeyboardMarkup([[button]], resize_keyboard=True, one_time_keyboard=True)
    await update.message.reply_text(
        "⚠️ Iltimos, telefon raqamingizni yuboring, shunda sizga mahalla ma'lumotlarini ko'rsatish imkoniyati beriladi.",
        reply_markup=keyboard
    )


async def contact_handler(update, context):
    """Kontakt qabul qilish va yangilash"""
    try:
        if not update.message or not update.message.contact:
            return

        contact = update.message.contact
        phone = contact.phone_number
        user_id = update.effective_user.id

        conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
        cursor = conn.cursor()

        try:
            cursor.execute('''
                UPDATE foydalanuvchilar
                SET phone = ?, last_seen = CURRENT_TIMESTAMP
                WHERE user_id = ?
            ''', (phone, user_id))
            conn.commit()
            print(f"✅ Foydalanuvchi {user_id} telefon raqamini kiritdi: {phone}")
        except Exception as e:
            print(f"❌ Ma'lumotlar bazasiga saqlashda xato: {e}")
            conn.rollback()
        finally:
            conn.close()

        await update.message.reply_text(
            "✅ *Telefon raqamingiz muvaffaqiyatli saqlandi!*",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown"
        )

        keyboard = [
            [
                InlineKeyboardButton("🇺🇿 O'zbek tili", callback_data="lang_uz"),
                InlineKeyboardButton("🇷🇺 Русский язык", callback_data="lang_ru")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("🌍 Iltimos, tilni tanlang:", reply_markup=reply_markup)

    except Exception as e:
        print(f"❌ Kontakt qabul qilishda xato: {e}")


async def start(update, context):
    """/start buyrug'i - asosiy logika"""
    phone_exists = await save_or_update_user(update, context)

    if not phone_exists:
        await ask_contact(update, context)
    else:
        keyboard = [
            [
                InlineKeyboardButton("🇺🇿 O'zbek tili", callback_data="lang_uz"),
                InlineKeyboardButton("🇷🇺 Русский язык", callback_data="lang_ru")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "✅ Sizning telefon raqamingiz allaqachon saqlangan!\n\n🌍 Iltimos, tilni tanlang:",
            reply_markup=reply_markup
        )


async def handle_admin_command(update, context):
    """/admin buyrug'i - Admin panelga kirish"""
    await admin_menu(update, context)


async def button_handler(update, context):
    """Callback tugmalari uchun handler"""
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = update.effective_user.id

    try:
        # ==================== ADMIN CALLBACKLARI ====================
        if data == "admin_manage_mahalla":
            if not is_admin(user_id):
                await query.edit_message_text("❌ Ruxsat yo'q!")
                return
            await admin_manage_mahalla(update, context)

        elif data == "admin_back_main":
            if not is_admin(user_id):
                return
            await admin_menu(update, context)

        elif data.startswith("admin_tuman_"):
            if not is_admin(user_id):
                return
            tuman_kodi = data.replace("admin_tuman_", "")
            await admin_show_mahallalar_with_count(update, context, tuman_kodi)

        elif data.startswith("admin_delete_mahalla_"):
            if not is_admin(user_id):
                return
            mahalla_id = int(data.replace("admin_delete_mahalla_", ""))
            await admin_delete_mahalla_confirm(update, context, mahalla_id)

        elif data.startswith("admin_delete_confirm_"):
            if not is_admin(user_id):
                return
            mahalla_id = int(data.replace("admin_delete_confirm_", ""))
            await admin_delete_mahalla_execute(update, context, mahalla_id)

        elif data.startswith("admin_cancel_delete_"):
            if not is_admin(user_id):
                return
            mahalla_id = int(data.replace("admin_cancel_delete_", ""))
            await admin_show_mahallalar_with_count(update, context, "nukus_shahar")

        elif data.startswith("admin_edit_mahalla_"):
            if not is_admin(user_id):
                return
            mahalla_id = int(data.replace("admin_edit_mahalla_", ""))
            await admin_edit_mahalla_staff(update, context, mahalla_id)

        elif data.startswith("admin_edit_xodim_"):
            if not is_admin(user_id):
                return
            parts = data.split("_")
            xodim_id = int(parts[3])
            mahalla_id = int(parts[4])
            await admin_edit_xodim_details(update, context, xodim_id, mahalla_id)

        elif data.startswith("admin_change_name_"):
            if not is_admin(user_id):
                return
            parts = data.split("_")
            xodim_id = int(parts[3])
            mahalla_id = int(parts[4])
            context.user_data['edit_type'] = 'name'
            context.user_data['xodim_id'] = xodim_id
            context.user_data['mahalla_id'] = mahalla_id
            await query.edit_message_text("👤 *Yangi F.I.O. sini yozing:*", parse_mode="Markdown")

        elif data.startswith("admin_change_phone_"):
            if not is_admin(user_id):
                return
            parts = data.split("_")
            xodim_id = int(parts[3])
            mahalla_id = int(parts[4])
            context.user_data['edit_type'] = 'phone'
            context.user_data['xodim_id'] = xodim_id
            context.user_data['mahalla_id'] = mahalla_id
            await query.edit_message_text("📞 *Yangi telefon raqamni yozing:*", parse_mode="Markdown")

        elif data == "admin_edit_staff":
            if not is_admin(user_id):
                return
            await admin_manage_mahalla(update, context)

        elif data == "admin_back":
            if not is_admin(user_id):
                return
            await admin_menu(update, context)

        # ==================== ODDIY USERLAR UCHUN ====================
        elif data == "lang_uz":
            save_pending_action(user_id, 'language_selection', {'lang': 'uz'})
            await show_main_menu(update, context, lang="uz")
        elif data == "lang_ru":
            save_pending_action(user_id, 'language_selection', {'lang': 'ru'})
            await show_main_menu(update, context, lang="ru")
        elif data == "back_uz" or data == "back_ru":
            lang = "uz" if data == "back_uz" else "ru"
            await start_from_callback(update, context, lang)
        elif data == "back_to_main_uz" or data == "back_to_main_ru":
            lang = "uz" if data == "back_to_main_uz" else "ru"
            await show_main_menu(update, context, lang=lang)
        elif data == "news_uz" or data == "news_ru":
            lang = "uz" if data == "news_uz" else "ru"
            await send_news(update, context, lang)
        elif data == "stats_uz" or data == "stats_ru":
            lang = "uz" if data == "stats_uz" else "ru"
            await send_stats(update, context, lang)
        elif data == "mahalla_uz" or data == "mahalla_ru":
            lang = "uz" if data == "mahalla_uz" else "ru"
            await show_district_menu(update, context, lang)
        elif data.startswith("tuman_"):
            parts = data.split("_")
            if len(parts) >= 3:
                lang = parts[1]
                tuman_kodi = "_".join(parts[2:])
                save_pending_action(user_id, 'mahalla_request', {
                    'tuman_kodi': tuman_kodi,
                    'lang': lang
                })
                await show_mahalla_list(update, context, tuman_kodi=tuman_kodi, lang=lang)
        elif data.startswith("mahalla_detail_"):
            parts = data.split("_")
            if len(parts) < 4:
                await query.message.reply_text("❌ Noto'g'ri ma'lumot formati.")
                return

            lang = parts[2]
            try:
                mahalla_index = int(parts[-1])
                tuman_kodi = "_".join(parts[3:-1])
                save_pending_action(user_id, 'mahalla_details', {
                    'tuman_kodi': tuman_kodi,
                    'lang': lang,
                    'mahalla_index': mahalla_index
                })
                await show_mahalla_details(update, context, tuman_kodi, lang, mahalla_index)
            except (ValueError, IndexError):
                await query.message.reply_text("❌ Ma'lumotlarni tahlil qilishda xatolik.")
                return
    except Exception as e:
        print(f"❌ Button handler xatosi: {e}")
        save_pending_action(user_id, 'error_recovery', {'callback_data': data})


async def show_main_menu(update, context, lang="uz"):
    """Asosiy menyu"""
    if lang == "uz":
        text = (
            "✅ *Siz O'zbek tilini tanladingiz!*\n\n"
            "🏛️ *Qoraqalpoğiston Respublikasi*\n"
            "*Mahalla xodimlari ma'lumot tizimi*\n\n"
            "Quyidagi bo'limlardan birini tanlang:"
        )
        buttons = [
            [InlineKeyboardButton("📰 So'nggi yangiliklar", callback_data="news_uz")],
            [InlineKeyboardButton("📊 Statistika", callback_data="stats_uz")],
            [InlineKeyboardButton("🏘️ Mening mahallam", callback_data="mahalla_uz")],
            [InlineKeyboardButton("🏘️ O'zbekiston bo'yicha mahallalar 🔗", url="https://t.me/Stikerch_bot")],
            [InlineKeyboardButton("🔙 Orqaga", callback_data="back_uz")]
        ]
    else:
        text = (
            "✅ *Вы выбрали русский язык!*\n\n"
            "🏛️ *Республика Каракалпакстан*\n"
            "*Информационная система сотрудников махалли*\n\n"
            "Выберите раздел:"
        )
        buttons = [
            [InlineKeyboardButton("📰 Последние новости", callback_data="news_ru")],
            [InlineKeyboardButton("📊 Статистика", callback_data="stats_ru")],
            [InlineKeyboardButton("🏘️ Моя махалля", callback_data="mahalla_ru")],
            [InlineKeyboardButton("🎓 Перейти в NDTU Test Bot", url="https://t.me/NDTUS_bot")],
            [InlineKeyboardButton("🔙 Назад", callback_data="back_ru")]
        ]

    reply_markup = InlineKeyboardMarkup(buttons)
    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Asosiy menyu xatosi ({lang}): {e}")


async def show_district_menu(update, context, lang="uz"):
    """17 ta tumanni ko'rsatish"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT tuman_nomi, tuman_kodi FROM tumanlar ORDER BY tuman_nomi")
        tumanlar = cursor.fetchall()
    except Exception as e:
        print(f"❌ Tumanlar ro'yxatini olishda xato: {e}")
        tumanlar = []
    finally:
        conn.close()

    if lang == "uz":
        text = "🏘️ *\"Mening mahallam\" bo'limi*\n\n📍 Qoraqalpoğiston Respublikasi tumanlari:\n\nO'z tumaningizni tanlang:"
    else:
        text = "🏘️ *Раздел \"Моя махалля\"*\n\n📍 Районы Республики Каракалпакстан:\n\nВыберите ваш район:"

    keyboard = []
    for i in range(0, len(tumanlar), 2):
        row = []
        for j in range(2):
            if i + j < len(tumanlar):
                tuman_nomi, tuman_kodi = tumanlar[i + j]
                row.append(InlineKeyboardButton(
                    f"📍 {tuman_nomi}",
                    callback_data=f"tuman_{lang}_{tuman_kodi}"
                ))
        keyboard.append(row)

    back_data = "back_to_main_uz" if lang == "uz" else "back_to_main_ru"
    keyboard.append([InlineKeyboardButton("🔙 Orqaga" if lang == "uz" else "🔙 Назад", callback_data=back_data)])

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Tuman menyusi xatosi ({lang}): {e}")


async def show_mahalla_list(update, context, tuman_kodi, lang="uz"):
    """Tanlangan tumandagi mahallalarni ko'rsatish"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute('''
                    SELECT m.mahalla_nomi, t.tuman_nomi
                    FROM mahallalar m
                    JOIN tumanlar t ON m.tuman_id = t.tuman_id
                    WHERE t.tuman_kodi = ?
                    ORDER BY m.mahalla_nomi
                ''', (tuman_kodi,))
        result = cursor.fetchall()

        if result:
            mahallalar = [row[0] for row in result]
            tuman_nomi = result[0][1]
        else:
            mahallalar = []
            tuman_nomi = "Noma'lum tuman"

    except Exception as e:
        print(f"❌ Mahallalar ro'yxatini olishda xato: {e}")
        mahallalar = []
        tuman_nomi = "Xato"
    finally:
        conn.close()

    if lang == "uz":
        text = f"🏘️ *{tuman_nomi}*\n\n📍 Mahallalar ro'yxati:\nKerakli mahallani tanlang:"
        back_text = "🔙 Orqaga"
    else:
        text = f"🏘️ *{tuman_nomi}*\n\n📍 Список махаллей:\nВыберите нужную махаллю:"
        back_text = "🔙 Назад"

    keyboard = []
    for i in range(0, len(mahallalar), 2):
        row = []
        if i < len(mahallalar):
            row.append(InlineKeyboardButton(
                f"🏘{mahallalar[i]}",
                callback_data=f"mahalla_detail_{lang}_{tuman_kodi}_{i}"
            ))
        if i + 1 < len(mahallalar):
            row.append(InlineKeyboardButton(
                f"🏘{mahallalar[i + 1]}",
                callback_data=f"mahalla_detail_{lang}_{tuman_kodi}_{i + 1}"
            ))
        keyboard.append(row)

    main_back_data = "mahalla_uz" if lang == "uz" else "mahalla_ru"
    keyboard.append([InlineKeyboardButton(back_text, callback_data=main_back_data)])

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Mahalla ro'yxati xatosi ({tuman_kodi}, {lang}): {e}")


async def show_mahalla_details(update, context, tuman_kodi, lang, mahalla_index):
    """Mahalla xodimlari haqida batafsil ma'lumot"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute('''
                    SELECT m.mahalla_nomi, m.mahalla_id, t.tuman_nomi
                    FROM mahallalar m
                    JOIN tumanlar t ON m.tuman_id = t.tuman_id
                    WHERE t.tuman_kodi = ?
                    ORDER BY m.mahalla_nomi
                ''', (tuman_kodi,))
        mahallalar = cursor.fetchall()

        if mahalla_index >= len(mahallalar):
            selected_mahalla = "Noma'lum mahalla"
            mahalla_id = None
            tuman_nomi = "Noma'lum tuman"
        else:
            selected_mahalla, mahalla_id, tuman_nomi = mahallalar[mahalla_index]

        positions_order = [
            "Mahalla raisi",
            "Profilaktika inspektori",
            "Xotin-qizlar faoli",
            "Xokim yordamchisi",
            "Yoshlar yetakchisi",
            "Ijtimoiy xodimi",
            "Soliq xodimi"
        ]

        xodimlar = []
        if mahalla_id:
            for pos in positions_order:
                cursor.execute('''
                            SELECT position, full_name, phone
                            FROM xodimlar
                            WHERE mahalla_id = ? AND position = ?
                        ''', (mahalla_id, pos))
                row = cursor.fetchone()
                if row:
                    xodimlar.append(row)
                else:
                    xodimlar.append((pos, "VAKANT", "VAKANT"))
        else:
            xodimlar = []

    except Exception as e:
        print(f"❌ Mahalla detallarini olishda xato: {e}")
        selected_mahalla = "Xato"
        tuman_nomi = "Xato"
        xodimlar = []
    finally:
        conn.close()

    emoji_list = ["👨‍💼", "👮‍♂️", "👩‍💼", "🏛️", "👨‍🎓", "📋", "💰"]

    if lang == "uz":
        text_lines = [
            f"🏘️ *{selected_mahalla}*",
            f"📍 *{tuman_nomi}*",
            "",
            "*Mahalla xodimlari:*",
            ""
        ]
    else:
        text_lines = [
            f"🏘️ *{selected_mahalla}*",
            f"📍 *{tuman_nomi}*",
            "",
            "*Сотрудники махалли:*",
            ""
        ]

    for idx, xodim in enumerate(xodimlar):
        position, full_name, phone = xodim
        emoji = emoji_list[idx % len(emoji_list)]

        text_lines.append(f"{emoji} *{position}:*")
        text_lines.append(f"👤 {full_name}")

        if phone != "VAKANT":
            clean_phone = "".join(filter(str.isdigit, phone))
            if len(clean_phone) == 9:
                formatted_phone = "+998" + clean_phone
            elif len(clean_phone) == 12 and clean_phone.startswith("998"):
                formatted_phone = "+" + clean_phone
            else:
                formatted_phone = phone

            text_lines.append(f"📞 [{formatted_phone}](tel:{formatted_phone.replace('+', '')})")
        else:
            text_lines.append("📞 *VAKANT*")

        text_lines.append("")

    text = "\n".join(text_lines).strip()

    if lang == "uz":
        back_text = "🔄 Boshqa mahalla"
        main_text = "🔙 Tumanlar ro'yxati"
        district_data = f"tuman_{lang}_{tuman_kodi}"
        main_data = "mahalla_uz"
    else:
        back_text = "🔄 Другая махалля"
        main_text = "🔙 Список районов"
        district_data = f"tuman_{lang}_{tuman_kodi}"
        main_data = "mahalla_ru"

    keyboard = [
        [InlineKeyboardButton(back_text, callback_data=district_data)],
        [InlineKeyboardButton(main_text, callback_data=main_data)]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown",
            disable_web_page_preview=True
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Mahalla detallari xatosi ({tuman_kodi}, {lang}, index={mahalla_index}): {e}")


async def send_news(update, context, lang="uz"):
    """Yangiliklar bo'limi"""
    if lang == "uz":
        text = (
            "📰 *So'nggi yangiliklar (Qoraqalpoğiston):*\n\n"
            "🏛️ *22-oktyabr 2025:* Respublikada mahalla xodimlari uchun yangi axborot tizimi ishga tushirildi.\n\n"
            "📊 *20-oktyabr 2025:* Barcha 17 ta tumandagi mahallalar ma'lumotlar bazasi yangilandi.\n\n"
            "👥 *18-oktyabr 2025:* Mahalla faollari uchun treninglar boshlanishi e'lon qilindi.\n\n"
            "🔐 *15-oktyabr 2025:* Raqamli xizmatlar xavfsizligi kuchaytirildi.\n\n"
            "💡 *09-noyabr 2025:* Qoraqapolpog'iston Respublikasi 17 ta tuman mahallalari xodimlari to'g'risida ma'lumotlar to'liq joylandi\n\n"
            "📱 Yangiliklar har kuni yangilanadi!"
        )
        back_data = "back_to_main_uz"
    else:
        text = (
            "📰 *Последние новости (Каракалпакстан):*\n\n"
            "🏛️ *22 октября 2025:* В республике запущена новая информационная система для сотрудников махаллей.\n\n"
            "📊 *20 октября 2025:* Обновлена база данных махаллей во всех 17 районах.\n\n"
            "👥 *18 октября 2025:* Объявлено о начале тренингов для активистов махаллей.\n\n"
            "🔐 *15 октября 2025:* Усилена безопасность цифровых сервисов.\n\n"
            "💡 *12 октября 2025:* Запускаются новые проекты для молодежи.\n\n"
            "📱 Новости обновляются ежедневно!"
        )
        back_data = "back_to_main_ru"

    keyboard = [[InlineKeyboardButton("🔙 Bosh menyu" if lang == "uz" else "🔙 Главное меню", callback_data=back_data)]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Yangiliklar xatosi ({lang}): {e}")


async def send_stats(update, context, lang="uz"):
    """Statistika bo'limi"""
    conn = sqlite3.connect('qoraqalpogiston_mahalla.db')
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM tumanlar")
        tumanlar_soni = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM mahallalar")
        mahallalar_soni = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM xodimlar WHERE full_name != 'VAKANT'")
        band_xodimlar = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM xodimlar")
        jami_xodimlar = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM foydalanuvchilar")
        foydalanuvchilar = cursor.fetchone()[0]

    except Exception as e:
        print(f"❌ Statistika olishda xato: {e}")
        tumanlar_soni = mahallalar_soni = band_xodimlar = jami_xodimlar = foydalanuvchilar = 0
    finally:
        conn.close()

    if lang == "uz":
        text = (
            "📊 *Qoraqalpoğiston Respublikasi statistikasi:*\n\n"
            f"🏛️ **Tumanlar soni:** {tumanlar_soni} ta\n"
            f"🏘️ **Mahallalar soni:** {mahallalar_soni} ta\n"
            f"👥 **Jami xodimlar:** {jami_xodimlar} ta\n"
            f"✅ **Band lavozimlar:** {band_xodimlar} ta\n"
            f"❌ **Bo'sh lavozimlar:** {jami_xodimlar - band_xodimlar} ta\n"
            f"📱 **Bot foydalanuvchilari:** {foydalanuvchilar} ta\n\n"
            f"📈 **To'ldirilganlik:** {round((band_xodimlar / jami_xodimlar) * 100) if jami_xodimlar > 0 else 0}%\n\n"
            "📅 Ma'lumotlar har kuni yangilanadi."
        )
        back_data = "back_to_main_uz"
    else:
        text = (
            "📊 *Статистика Республики Каракалпакстан:*\n\n"
            f"🏛️ **Количество районов:** {tumanlar_soni}\n"
            f"🏘️ **Количество махаллей:** {mahallalar_soni}\n"
            f"👥 **Всего должностей:** {jami_xodimlar}\n"
            f"✅ **Занятые должности:** {band_xodimlar}\n"
            f"❌ **Вакантные должности:** {jami_xodimlar - band_xodimlar}\n"
            f"📱 **Пользователи бота:** {foydalanuvchilar}\n\n"
            f"📈 **Заполненность:** {round((band_xodimlar / jami_xodimlar) * 100) if jami_xodimlar > 0 else 0}%\n\n"
            "📅 Данные обновляются ежедневно."
        )
        back_data = "back_to_main_ru"

    keyboard = [[InlineKeyboardButton("🔙 Bosh menyu" if lang == "uz" else "🔙 Главное меню", callback_data=back_data)]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Statistika xatosi ({lang}): {e}")


async def start_from_callback(update, context, lang="uz"):
    """Tilni qayta tanlash"""
    keyboard = [
        [
            InlineKeyboardButton("🇺🇿 O'zbek tili", callback_data="lang_uz"),
            InlineKeyboardButton("🇷🇺 Русский язык", callback_data="lang_ru")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if lang == "uz":
        text = "🌍 *Tilni qayta tanlang:*\n\n🏛️ *Qoraqalpoğiston Respublikasi*\nMahalla xodimlari axborot tizimi"
    else:
        text = "🌍 *Выберите язык:*\n\n🏛️ *Республика Каракалпакстан*\nИнформационная система сотрудников махалли"

    try:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            print(f"❌ Til tanlash xatosi ({lang}): {e}")



def main():
    """Asosiy funksiya"""
    print("🔧 Ma'lumotlar bazasi sozlanmoqda...")
    init_db()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", handle_admin_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, admin_input_handler))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.CONTACT, contact_handler))

    print("🔄 Bot ishga tushirilmoqda...")
    print("✅ Qoraqalpoğiston mahalla xodimlari boti tayyor!")

    print("📱 /start buyrug'ini yuboring.")
    print("📊 17 ta tuman va mahallalar ma'lumotlar bazasiga yuklandi.")
    print("👨‍💼 Admin paneli: /admin")

    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⏹️ Bot to'xtatildi!")
    except Exception as e:
        print(f"❌ Bot ishga tushirishda xato: {e}")
        import traceback

        traceback.print_exc()