import os
import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from deepseek import DeepSeek

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация DeepSeek
client = DeepSeek(api_key=os.getenv("DEEPSEEK_API_KEY"))

# Клавиатуры
main_keyboard = ReplyKeyboardMarkup([
    [KeyboardButton("🛠️ Исправление ошибок"), KeyboardButton("👥 Перевод в 3 лицо")]
], resize_keyboard=True)

gender_keyboard = ReplyKeyboardMarkup([
    [KeyboardButton("👨 Мужской"), KeyboardButton("👩 Женский")]
], resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Выберите режим работы:",
        reply_markup=main_keyboard
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    
    if text == "🛠️ Исправление ошибок":
        context.user_data['mode'] = 'correct'
        await update.message.reply_text("Отправьте текст для исправления ошибок:")
    
    elif text == "👥 Перевод в 3 лицо":
        context.user_data['mode'] = 'third_person'
        await update.message.reply_text("Отправьте текст для перевода в 3 лицо:")
    
    elif text in ["👨 Мужской", "👩 Женский"]:
        context.user_data['gender'] = 'male' if text == "👨 Мужской" else 'female'
        await update.message.reply_text("Отправьте текст для преобразования:")
    
    elif 'mode' in context.user_data:
        await process_text(update, context)
    
    else:
        await update.message.reply_text("Выберите режим работы:", reply_markup=main_keyboard)

async def process_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    mode = context.user_data.get('mode')
    
    try:
        if mode == 'correct':
            prompt = """Ты - профессиональный редактор юридических документов. Дознаватель и следователь. Проверь текст на:

1. Грамматические, пунктуационные, речевые и иные ошибки

Требования:
- Сохрани все имена, даты, цифры БЕЗ ИЗМЕНЕНИЙ (за исключением спряжений)
- Не меняй юридические термины и процессуальные формулировки, английские слова
- Сохрани исходную структуру документа
- Сохрани форматирование. То есть исправь все ошибки но не вздумай менять форматы написания времени, дат, фамилий. Не надо ничего перефразировать.
- Все изменения выдели **жирным шрифтом**

Верни ТОЛЬКО исправленный текст без пояснений.

Текст: """ + user_text
        
        else:  # third_person
            gender = context.user_data.get('gender', 'male')
            gender_pronouns = "он, его, ему, им, нем" if gender == 'male' else "она, её, ей, ею, ней"
            
            prompt = f"""Ты - помощник дознавателя. Перепиши текст протокола в третьем лице.

ПРАВИЛА:
1. Замени все местоимения 1-го лица (я, мы, мне, нас) на: {gender_pronouns}
2. Сохрани ВСЕ фактические обстоятельства без изменений
3. Не меняй даты, имена, адреса, цифры
4. Ничего не перефразируй
5. Исправь спряжение глаголов и иных частей речи после смены лица
6. Проверь исправленный текст на грамматические, пунктуационные и речевые ошибки
7. Запрещено использовать: "тот", "та", "той", "тому", а также фамилию лица, от чьего имени был исходный текст. Остальные фамилии и имена должны быть сохранены.
8. Все изменения выдели **жирным шрифтом**

Верни ТОЛЬКО преобразованный текст без пояснений.

Текст: """ + user_text

        # Отправляем запрос в DeepSeek
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        
        result = response.choices[0].message.content
        
        # Отправляем результат
        await update.message.reply_text(
            f"Результат:\n\n{result}\n\n📋 Скопируйте текст",
            reply_markup=main_keyboard
        )
        
        # Сбрасываем режим
        if mode == 'third_person':
            context.user_data.pop('gender', None)
        context.user_data.pop('mode', None)
        
    except Exception as e:
        logger.error(f"Error: {e}")
        await update.message.reply_text("Ошибка обработки. Попробуйте снова.")

def main():
    app = Application.builder().token(os.getenv("TELEGRAM_BOT_TOKEN")).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    app.run_polling()

if __name__ == "__main__":
    main()
