import os
import logging
import asyncio
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hi! Send me a TikTok video URL and I will download it for you."
    )

async def download_video(url: str, chat_id: int):
    ydl_opts = {
        'outtmpl': f'downloads/{chat_id}_%(id)s.%(ext)s',
        'format': 'bestvideo+bestaudio/best',
        'merge_output_format': 'mp4',
    }
    
    if not os.path.exists('downloads'):
        os.makedirs('downloads')

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            return filename
    except Exception as e:
        logger.error(f"Error downloading video: {e}")
        raise e

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message:
        return

    text = message.text or message.caption or ""
    chat_id = update.effective_chat.id
    chat_type = update.effective_chat.type

    if "tiktok.com" in text:
        import re
        url_match = re.search(r'(https?://(?:www\.|vm\.|vt\.)?tiktok\.com/[^\s]+)', text)
        if url_match:
            url = url_match.group(1)
        else:
            if chat_type == "private":
                await message.reply_text("Could not extract a valid TikTok URL.")
            return

        status_msg = await message.reply_text("Downloading video... please wait.")

        try:
            file_path = await download_video(url, chat_id)
            
            if file_path and os.path.exists(file_path):
                await message.reply_text("Uploading video...")
                await message.reply_video(video=open(file_path, 'rb'))
                await status_msg.delete()
                
                os.remove(file_path)
            else:
                await status_msg.edit_text("Failed to process the video.")

        except Exception as e:
            logger.error(f"Error processing URL {url}: {e}")
            await status_msg.edit_text(f"Sorry, an error occurred: {str(e)}")
    
    else:
        if chat_type == "private":
            await message.reply_text("That doesn't look like a TikTok URL. Please send a valid link.")

def main():
    if not BOT_TOKEN:
        print("Error: BOT_TOKEN not found in .env file.")
        return

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot is running...")
    application.run_polling()

if __name__ == "__main__":
    main()
