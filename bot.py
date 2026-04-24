import openai
import os
import sqlite3
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

# --- AYARLAR ---
# BotFather'dan aldığın o uzun Token'ı buraya yapıştır
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_KEY = os.getenv("GROQ_KEY")

if not TELEGRAM_TOKEN or not GROQ_KEY:
    print("HATA: API anahtarları bulunamadı!")

client = openai.OpenAI(api_key=GROQ_KEY, base_url="https://api.groq.com/openai/v1")

# SQL Ayarları
db = sqlite3.connect("bot_memory.db", check_same_thread=False)
cursor = db.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS messages (role TEXT, content TEXT)")
db.commit()

async def sohbet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    
    # 1. SQL'den eski mesajları çek (Hafıza)
    cursor.execute("SELECT role, content FROM messages")
    rows = cursor.fetchall()
    memory = [{"role": row[0], "content": row[1]} for row in rows]
    
    # 2. Kullanıcının mesajını ekle ve SQL'e kaydet
    memory.append({"role": "user", "content": user_text})
    cursor.execute("INSERT INTO messages (role, content) VALUES (?, ?)", ("user", user_text))
    db.commit()

    # 3. Groq API'den cevap al
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=memory
    )
    bot_cevap = response.choices[0].message.content

    # 4. Botun cevabını SQL'e kaydet ve Telegram'a gönder
    cursor.execute("INSERT INTO messages (role, content) VALUES (?, ?)", ("assistant", bot_cevap))
    db.commit()
    
    await update.message.reply_text(bot_cevap)

if __name__ == '__main__':
    print("Bot başlatıldı... Kanki Telegram'dan yazmanı bekliyorum!")
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), sohbet))
    app.run_polling()