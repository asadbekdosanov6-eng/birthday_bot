"""
🎂 Birthday Bot — считает дни до дня рождения
Просто запусти: python birthday_bot.py
"""

import json
import os
from datetime import datetime, date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)

# ═══════════════════════════════════════════════════════════
# НАСТРОЙКИ — ЗАМЕНИ ТОКЕН!
# ═══════════════════════════════════════════════════════════
BOT_TOKEN = "8538928987:AAEbQVS2EgX6Dc4cX9wUZnnsRxwXGd35Zec"  # ← ВСТАВЬ СЮДА ТОКЕН ОТ @BotFather
DATA_FILE = "birthdays.json"

# Состояния для ConversationHandler
ASK_NAME, ASK_DATE = range(2)

# ═══════════════════════════════════════════════════════════
# ФУНКЦИИ РАБОТЫ С ДАННЫМИ
# ═══════════════════════════════════════════════════════════

def load_data():
    """Загружает базу дней рождений из файла"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_data(data):
    """Сохраняет базу дней рождений в файл"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def calculate_days_left(birth_date_str):
    """Считает сколько дней осталось до дня рождения"""
    try:
        birth_date = datetime.strptime(birth_date_str, "%d.%m.%Y").date()
    except ValueError:
        try:
            birth_date = datetime.strptime(birth_date_str, "%d.%m").date()
        except ValueError:
            return None

    today = date.today()
    next_birthday = birth_date.replace(year=today.year)

    if next_birthday < today:
        next_birthday = birth_date.replace(year=today.year + 1)

    days_left = (next_birthday - today).days
    age = next_birthday.year - birth_date.year

    return days_left, age, next_birthday


# ═══════════════════════════════════════════════════════════
# КРАСИВЫЕ СООБЩЕНИЯ
# ═══════════════════════════════════════════════════════════

def main_menu_keyboard():
    """Главное меню с кнопками"""
    keyboard = [
        [InlineKeyboardButton("🎂 Добавить день рождения", callback_data="add")],
        [InlineKeyboardButton("📋 Мои записи", callback_data="list")],
        [InlineKeyboardButton("⏳ До ближайшего ДР", callback_data="nearest")],
        [InlineKeyboardButton("❓ Помощь", callback_data="help")],
    ]
    return InlineKeyboardMarkup(keyboard)


# ═══════════════════════════════════════════════════════════
# ОБРАБОТЧИКИ КОМАНД
# ═══════════════════════════════════════════════════════════

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start — приветствие и меню"""
    user = update.effective_user
    text = (
        f"👋 <b>Привет, {user.first_name}!</b>\n\n"
        f"Я бот для подсчёта дней до дня рождения 🎉\n"
        f"Я помогу не забыть поздравить близких!\n\n"
        f"Выбери действие ниже 👇"
    )

    await update.message.reply_text(
        text,
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    text = (
        "📖 <b>Как пользоваться ботом:</b>\n\n"
        "🎂 <b>Добавить день рождения</b> — запиши имя и дату (например: 15.03.1995)\n"
        "📋 <b>Мои записи</b> — посмотри все сохранённые даты\n"
        "⏳ <b>До ближайшего ДР</b> — узнай, кого поздравить скорее всего\n\n"
        "💡 <b>Формат даты:</b> ДД.ММ.ГГГГ или ДД.ММ (если год не важен)\n\n"
        "Просто нажимай на кнопки! 😊"
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=main_menu_keyboard())
    else:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=main_menu_keyboard())


# ═══════════════════════════════════════════════════════════
# ДОБАВЛЕНИЕ ДНЯ РОЖДЕНИЯ (Conversation)
# ═══════════════════════════════════════════════════════════

async def add_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало добавления — спрашиваем имя"""
    query = update.callback_query
    await query.answer()

    await query.edit_message_text(
        "✏️ <b>Добавляем день рождения</b>\n\n"
        "Введи <b>имя</b> человека (или нажми /cancel для отмены):",
        parse_mode="HTML"
    )
    return ASK_NAME


async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получили имя, спрашиваем дату"""
    context.user_data["temp_name"] = update.message.text.strip()

    await update.message.reply_text(
        "📅 Отлично! Теперь введи <b>дату рождения</b>:\n\n"
        "• <code>15.03.1995</code> — с годом\n"
        "• <code>15.03</code> — без года\n\n"
        "Нажми /cancel для отмены.",
        parse_mode="HTML"
    )
    return ASK_DATE


async def ask_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получили дату, сохраняем"""
    user_id = str(update.effective_user.id)
    name = context.user_data.get("temp_name", "Без имени")
    date_str = update.message.text.strip()

    # Проверяем формат даты
    try:
        if len(date_str.split(".")) == 3:
            datetime.strptime(date_str, "%d.%m.%Y")
        else:
            datetime.strptime(date_str, "%d.%m")
    except ValueError:
        await update.message.reply_text(
            "❌ <b>Неправильный формат!</b>\n\n"
            "Введи дату как <code>15.03.1995</code> или <code>15.03</code>",
            parse_mode="HTML"
        )
        return ASK_DATE

    # Сохраняем
    data = load_data()
    if user_id not in data:
        data[user_id] = []

    data[user_id].append({"name": name, "date": date_str})
    save_data(data)

    # Показываем результат
    result = calculate_days_left(date_str)
    if result:
        days, age, next_bd = result
        text = (
            f"✅ <b>Сохранено!</b>\n\n"
            f"👤 <b>{name}</b>\n"
            f"🎂 Дата: <code>{date_str}</code>\n"
            f"📅 Следующий ДР: <b>{next_bd.strftime('%d.%m.%Y')}</b>\n"
            f"⏳ Осталось: <b>{days} дней</b>\n"
            f"🎉 Исполнится: <b>{age} лет</b>"
        )
    else:
        text = f"✅ <b>Сохранено!</b>\n\n👤 <b>{name}</b>\n🎂 Дата: <code>{date_str}</code>"

    await update.message.reply_text(text, parse_mode="HTML", reply_markup=main_menu_keyboard())
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена"""
    await update.message.reply_text("❌ Отменено.", reply_markup=main_menu_keyboard())
    return ConversationHandler.END


# ═══════════════════════════════════════════════════════════
# ПРОСМОТР ЗАПИСЕЙ
# ═══════════════════════════════════════════════════════════

async def list_birthdays(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать все записи пользователя"""
    query = update.callback_query
    await query.answer()

    user_id = str(update.effective_user.id)
    data = load_data()
    user_birthdays = data.get(user_id, [])

    if not user_birthdays:
        await query.edit_message_text(
            "📭 <b>У тебя пока нет записей.</b>\n\n"
            "Нажми «🎂 Добавить день рождения», чтобы начать!",
            parse_mode="HTML",
            reply_markup=main_menu_keyboard()
        )
        return

    text = "📋 <b>Твои записи:</b>\n\n"

    for i, entry in enumerate(user_birthdays, 1):
        result = calculate_days_left(entry["date"])
        if result:
            days, age, next_bd = result
            if days == 0:
                status = "🎉 <b>СЕГОДНЯ!</b>"
            elif days == 1:
                status = "⏳ Завтра"
            else:
                status = f"⏳ Через {days} дней"

            text += (
                f"{i}. <b>{entry['name']}</b>\n"
                f"   📅 {entry['date']} | {status} | {age} лет\n\n"
            )
        else:
            text += f"{i}. <b>{entry['name']}</b> — {entry['date']}\n\n"

    await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_menu_keyboard())


# ═══════════════════════════════════════════════════════════
# БЛИЖАЙШИЙ ДЕНЬ РОЖДЕНИЯ
# ═══════════════════════════════════════════════════════════

async def nearest_birthday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать ближайший день рождения"""
    query = update.callback_query
    await query.answer()

    user_id = str(update.effective_user.id)
    data = load_data()
    user_birthdays = data.get(user_id, [])

    if not user_birthdays:
        await query.edit_message_text(
            "📭 <b>У тебя пока нет записей.</b>\n\n"
            "Нажми «🎂 Добавить день рождения», чтобы начать!",
            parse_mode="HTML",
            reply_markup=main_menu_keyboard()
        )
        return

    # Ищем ближайший
    nearest = None
    min_days = float('inf')

    for entry in user_birthdays:
        result = calculate_days_left(entry["date"])
        if result:
            days, age, next_bd = result
            if days < min_days:
                min_days = days
                nearest = (entry, days, age, next_bd)

    if nearest:
        entry, days, age, next_bd = nearest
        if days == 0:
            text = (
                f"🎉🎉🎉 <b>СЕГОДНЯ ДЕНЬ РОЖДЕНИЯ!</b> 🎉🎉🎉\n\n"
                f"👤 <b>{entry['name']}</b>\n"
                f"🎂 Исполняется <b>{age} лет</b>!\n\n"
                f"Не забудь поздравить! 💐🎁"
            )
        else:
            text = (
                f"⏳ <b>Ближайший день рождения:</b>\n\n"
                f"👤 <b>{entry['name']}</b>\n"
                f"📅 {next_bd.strftime('%d.%m.%Y')}\n"
                f"⏳ Осталось: <b>{days} дней</b>\n"
                f"🎉 Исполнится: <b>{age} лет</b>"
            )
    else:
        text = "❌ Не удалось рассчитать даты."

    await query.edit_message_text(text, parse_mode="HTML", reply_markup=main_menu_keyboard())


# ═══════════════════════════════════════════════════════════
# ОБРАБОТКА КНОПОК
# ═══════════════════════════════════════════════════════════

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатий на кнопки"""
    query = update.callback_query
    data = query.data

    if data == "list":
        return await list_birthdays(update, context)
    elif data == "nearest":
        return await nearest_birthday(update, context)
    elif data == "help":
        return await help_command(update, context)

    await query.answer()


# ═══════════════════════════════════════════════════════════
# ГЛАВНАЯ ФУНКЦИЯ
# ═══════════════════════════════════════════════════════════

def main():
    print("🚀 Запускаю бота...")

    # Создаём приложение
    application = Application.builder().token(BOT_TOKEN).build()

    # Conversation для добавления ДР
    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_start, pattern="^add$")],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_name)],
            ASK_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_date)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(button_handler))

    print("✅ Бот запущен! Нажми Ctrl+C для остановки.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
