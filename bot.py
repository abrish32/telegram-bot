
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, CommandHandler, ContextTypes


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN not set. Put your token in an environment variable or .env file")


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent
COURSES_DIR = BASE_DIR / "courses"


def get_courses():
    courses = []
    if not COURSES_DIR.exists():
        return courses
    for entry in sorted(COURSES_DIR.iterdir()):
        if entry.is_dir():
            courses.append(entry.name)
    return courses


def get_chapter_files(course_name):
    course_path = COURSES_DIR / course_name
    if not course_path.exists() or not course_path.is_dir():
        return []
    files = []
    for p in sorted(course_path.iterdir()):
        if p.is_file() and p.suffix.lower() in (".pdf",):
            files.append(p.name)
    return files


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    courses = get_courses()
    if not courses:
        await update.message.reply_text("No courses found on server. Add folders under ./courses")
        return

    keyboard = []
    for course in courses:
        keyboard.append([InlineKeyboardButton(course, callback_data=f"course|{course}")])

    reply_markup = InlineKeyboardMarkup(keyboard)
    text = f"👋 Hello Student! 🎓\n\n📚 Select a subject below to get started on your learning journey!"
    await update.message.reply_text(text, reply_markup=reply_markup)


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()  
    data = query.data or ""

  
    parts = data.split("|")
    if parts[0] == "course" and len(parts) == 2:
        course = parts[1]
        chapters = get_chapter_files(course)
        if not chapters:
            await query.edit_message_text(f"No PDF chapters found for *{course}*.", parse_mode="Markdown")
            return

        keyboard = []
        for fname in chapters:
        
            keyboard.append([InlineKeyboardButton(fname, callback_data=f"chapter|{course}|{fname}")])

        keyboard.append([InlineKeyboardButton("⬅️ Back to courses", callback_data="back|courses")])
        await query.edit_message_text(f"Course: *{course}*\nChoose a chapter:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

    elif parts[0] == "chapter" and len(parts) == 3:
        course = parts[1]
        filename = parts[2]
        filepath = COURSES_DIR / course / filename
        if not filepath.exists():
            await query.edit_message_text("Sorry, that file was not found on the server.")
            return

   
        await query.message.reply_document(document=open(filepath, "rb"), filename=filename)
     
        chapters = get_chapter_files(course)
        keyboard = [[InlineKeyboardButton(fname, callback_data=f"chapter|{course}|{fname}")] for fname in chapters]
        keyboard.append([InlineKeyboardButton("⬅️ Back to courses", callback_data="back|courses")])
        await query.edit_message_text(f"Course: *{course}* — you received *{filename}*.", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

    elif parts[0] == "back" and parts[1] == "courses":
     
        courses = get_courses()
        keyboard = [[InlineKeyboardButton(c, callback_data=f"course|{c}") ] for c in courses]
        await query.edit_message_text("Choose a course:", reply_markup=InlineKeyboardMarkup(keyboard))

    else:
        await query.edit_message_text("Unknown action.")

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(callbacks))

    logger.info("Bot started (polling). Press Ctrl+C to stop.")
    app.run_polling()

if __name__ == "__main__":
    main()
