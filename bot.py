import telebot
from telebot import types
import requests
import time
import random
import os
from threading import Thread
from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot 24/7 faol ishlamoqda!"

@app.route('/ping')
def ping():
    return "OK", 200

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port, use_reloader=False)

def self_ping():
    render_url = os.environ.get("RENDER_EXTERNAL_URL")
    while True:
        time.sleep(600)
        if render_url:
            try:
                requests.get(f"{render_url}/ping", timeout=10)
            except Exception:
                pass

def keep_alive():
    Thread(target=run_web, daemon=True).start()
    Thread(target=self_ping, daemon=True).start()

TELEGRAM_BOT_TOKEN = "8857187455:AAFAxMk9Sp7E5FeAnJOCEm7WaGzeRlNFkeg"
GROQ_API_KEY = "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"

bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN, threaded=True, num_threads=4)

user_stats = {}
user_states = {}

VOCABULARY_LIST = [
    {"word": "Resilient", "pos": "adjective", "meaning": "Matonatli, qiyinchiliklarga yengilmaydigan", "example": "She is a resilient person who never gives up."},
    {"word": "Meticulous", "pos": "adjective", "meaning": "Har bir detalga e'tibor beradigan, o'ta mas'uliyatli", "example": "He is meticulous about his research work."},
    {"word": "Ubiquitous", "pos": "adjective", "meaning": "Hamma joyda uchraydigan, keng tarqalgan", "example": "Smartphones have become ubiquitous in daily life."},
    {"word": "Elaborate", "pos": "verb / adjective", "meaning": "Batafsil tushuntirmoq, mukammal ishlangan", "example": "Could you please elaborate on your plan?"},
    {"word": "Ameliorate", "pos": "verb", "meaning": "Yaxshilamoq, holatni ijobiy tomonga o'zgartirmoq", "example": "Steps were taken to ameliorate the living conditions."}
]

GRAMMAR_RULES = [
    "📌 **Used to vs. Be used to:**\n• *I used to swim* — Men ilgari suzardim (hozir suzmayman).\n• *I am used to swimming* — Men suzishga ko'nikib qolganman (odatimga aylangan).",
    "📌 **Present Perfect (Have/Has + V3):**\nO'tmishda sodir bo'lgan, lekin natijasi Hozirgi zamonda muhim bo'lgan harakatlar uchun ishlatiladi.\n*Misol:* I have lost my key (Kalitimni yo'qotib qo'ydim, hozir ham yonimda yo'q).",
    "📌 **First Conditional (Real Future):**\n*Formula:* If + Present Simple, Will + Verb.\n*Misol:* If it rains, I will stay at home (Agar yomg'ir yog'sa, uyda qolaman)."
]

def init_user(user_id):
    if user_id not in user_stats:
        user_stats[user_id] = {"texts_analyzed": 0, "voices_analyzed": 0, "words_learned": 0}
    if user_id not in user_states:
        user_states[user_id] = "general"

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("🌐 Tarjima qilish"),
        types.KeyboardButton("📝 Matn xatosini tekshirish
