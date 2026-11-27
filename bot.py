
import os
import io
from PIL import Image
from telegram import (
    Update, InputFile, InputSticker,
    InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.error import TelegramError
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN")
CHANNEL = "@ttl1f"
BOT_USERNAME = "ttl11f_bot"

async def subscribed(bot, user_id):
    try:
        member = await bot.get_chat_member(CHANNEL, user_id)
        return member.status in ("member", "administrator", "creator")
    except TelegramError:
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if not await subscribed(context.bot, user.id):
        keyboard = [
            [InlineKeyboardButton("📢 اشترك بالقناة", url="https://t.me/ttl1f")],
            [InlineKeyboardButton("✅ تحقّق من الاشتراك", callback_data="check")]
        ]
        await update.message.reply_text(
            "أهلاً بك في بوت صنع ملثقات تليجرام 🎨\n\n"
            "اشترك بقناتنا أولاً حتى تتمكن من استخدام البوت.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    await update.message.reply_text(
        "أهلاً بك! 🎉\n\n"
        "أرسل صورة وسأحوّلها إلى ملصق تيليجرام."
    )

async def check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await subscribed(context.bot, update.effective_user.id):
        await update.message.reply_text(
            "✅ تم التحقق من اشتراكك!\nأرسل صورة لصنع ملصق."
        )
    else:
        await update.message.reply_text(
            "❌ اشترك بالقناة أولاً: https://t.me/ttl1f"
        )

async def button_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if await subscribed(context.bot, query.from_user.id):
        await query.message.reply_text(
            "✅ أنت مشترك! أرسل صورة لصنع ملصق."
        )
    else:
        await query.answer("اشترك بالقناة أولاً!", show_alert=True)

def make_sticker(data):
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    image.thumbnail((512, 512))

    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    x = (512 - image.width) // 2
    y = (512 - image.height) // 2
    canvas.alpha_composite(image, (x, y))

    output = io.BytesIO()
    canvas.save(output, format="WEBP")
    output.seek(0)
    return output

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message = update.message

    if not await subscribed(context.bot, user.id):
        await message.reply_text(
            "🔒 اشترك بقناتنا أولاً:\nhttps://t.me/ttl1f"
        )
        return

    await message.reply_text("⏳ جاري صنع الملصق...")

    try:
        photo = message.photo[-1]
        file = await context.bot.get_file(photo.file_id)
        data = await file.download_as_bytearray()

        sticker = make_sticker(data)

        pack_name = f"stickers_{user.id}_by_{BOT_USERNAME}"
        title = f"ملصقات {user.first_name}"[:64]

        def create_input():
            sticker.seek(0)
            return InputSticker(
                sticker=InputFile(sticker, filename="sticker.webp"),
                emoji_list=["✨"],
                format="static"
            )

        try:
            await context.bot.create_new_sticker_set(
                user_id=user.id,
                name=pack_name,
                title=title,
                stickers=[create_input()],
                sticker_format="static"
            )
        except TelegramError:
            await context.bot.add_sticker_to_set(
                user_id=user.id,
                name=pack_name,
                sticker=create_input()
            )

        await message.reply_text(
            "✅ تم صنع الملصق بنجاح!\n\n"
            "📦 رابط حزمة ملصقاتك:\n"
            f"https://t.me/addstickers/{pack_name}"
        )

    except Exception as error:
        print("Error:", error)
        await message.reply_text(
            "حدث خطأ أثناء صنع الملصق. حاول مرة أخرى."
        )

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("check", check))
    app.add_handler(
        MessageHandler(filters.PHOTO, photo_handler)
    )
    app.add_handler(
        __import__("telegram").ext.CallbackQueryHandler(button_check, pattern="^check$")
    )

    print("Sticker bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
