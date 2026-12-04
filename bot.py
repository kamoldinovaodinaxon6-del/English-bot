```python
import telebot
from telebot import types
import requests
import time
import random
import os
import json
from threading import Thread
from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot ishlamoqda!"

@app.route('/ping')
def ping():
    return "OK", 200

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port, use_reloader=False)

def self_ping():
    url = os.environ.get("RENDER_EXTERNAL_URL")
    while True:
        time.sleep(600)
        if url:
            try:
                requests.get(f"{url}/ping", timeout=10)
            except Exception:
                pass

Thread(target=run_web, daemon=True).start()
Thread(target=self_ping, daemon=True).start()

TOKEN = "8857187455:AAFAxMk9Sp7E5FeAnJOCEm7WaGzeRlNFkeg"
GROQ_KEY = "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"
ADMIN_ID = 8432068597

bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=4)
user_states = {}
user_stats = {}
users_db = {}

DB_FILE = "users.json"

def load_users():
    global users_db
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                users_db = json.load(f)
        except Exception:
            users_db = {}

def save_users():
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(users_db, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

load_users()

VOCAB = [
    ("Resilient", "Matonatli", "She is a resilient person."),
    ("Meticulous", "O'ta mas'uliyatli", "He is meticulous about work."),
    ("Ubiquitous", "Hamma joyda uchraydigan", "Phones are ubiquitous today."),
    ("Elaborate", "Batafsil tushuntirmoq", "Please elaborate on your plan."),
    ("Ameliorate", "Yaxshilamoq", "Steps to ameliorate conditions.")
]

RULES = [
    "Used to vs Be used to:\nI used to swim - Ilgari suzardim.\nI am used to swimming - Suzishga ko'nikkanman.",
    "Present Perfect (Have/Has + V3):\nNatijasi hozir muhim bo'lgan o'tgan ish.\nMisol: I have lost my key.",
    "First Conditional:\nIf + Present Simple, Will + Verb.\nMisol: If it rains, I will stay home."
]

def get_menu(cid):
    m = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    m.add("🌐 Tarjima qilish", "📝 Matn tekshirish")
    m.add("❓ Savol-Javob", "🎙 Speaking tahlili")
    m.add("📚 Kun so'zi", "💡 Grammatika")
    m.add("📊 Statistika", "ℹ️ Yordam")
    if cid == ADMIN_ID:
        m.add("👑 Admin Panel")
    return m

def admin_menu():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    m.add("👥 Obunachilar soni", "📋 Obunachilar ro'yxati")
    m.add("📢 Hammaga xabar yuborish", "🔙 Asosiy menyu")
    return m

def ask_ai(sys_msg, text):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_KEY}"}
    for model in ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"]:
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": text}
            ],
            "temperature": 0.3
        }
        try:
            r = requests.post(url, json=data, headers=headers, timeout=15)
            if r.status_code == 200:
                return r.json()['choices'][0]['message']['content']
        except Exception:
            continue
    return "AI band, 5 soniyadan keyin qayta yozing."

@bot.message_handler(commands=['start'])
def start_cmd(msg):
    cid = msg.chat.id
    str_id = str(cid)
    user_states[cid] = "general"
    user_stats.setdefault(cid, {"txt": 0, "voc": 0, "wrd": 0})
    
    if str_id not in users_db:
        name = msg.from_user.first_name or "Noma'lum"
        uname = f"@{msg.from_user.username}" if msg.from_user.username else "yo'q"
        users_db[str_id] = {"name": name, "username": uname}
        save_users()
        if cid != ADMIN_ID:
            try:
                bot.send_message(
                    ADMIN_ID,
                    f"🔔 Yangi obunachi qo'shildi!\n👤 Ism: {name}\n🔗 Username: {uname}\n🆔 ID: {cid}\n📊 Jami: {len(users_db)} ta"
                )
            except Exception:
                pass

    txt = (
        "Salom! Men Ingliz tili AI ustozingizman!\n\n"
        "Menyudan kerakli bo'limni tanlang:"
    )
    bot.send_message(cid, txt, reply_markup=get_menu(cid))

@bot.message_handler(content_types=['voice'])
def voice_cmd(msg):
    cid = msg.chat.id
    user_stats.setdefault(cid, {"txt": 0, "voc": 0, "wrd": 0})
    user_stats[cid]["voc"] += 1
    wait = bot.reply_to(msg, "Ovoz tahlil qilinmoqda...")
    try:
        f_info = bot.get_file(msg.voice.file_id)
        f_url = f"https://api.telegram.org/file/bot{TOKEN}/{f_info.file_path}"
        audio = requests.get(f_url, timeout=15).content
        files = {
            'file': ('s.ogg', audio, 'audio/ogg'),
            'model': (None, 'whisper-large-v3-turbo')
        }
        headers = {"Authorization": f"Bearer {GROQ_KEY}"}
        r = requests.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers=headers, files=files, timeout=20
        )
        if r.status_code == 200:
            said = r.json().get('text', '')
            sys_p = "Analyze this English spoken sentence and give feedback in Uzbek."
            ans = ask_ai(sys_p, said)
            bot.edit_message_text(f"Siz aytdingiz: {said}\n\n{ans}", cid, wait.message_id)
        else:
            bot.edit_message_text("Ovozni tushunib bo'lmadi.", cid, wait.message_id)
    except Exception:
        bot.edit_message_text("Xatolik yuz berdi.", cid, wait.message_id)

@bot.message_handler(content_types=['photo', 'video', 'document', 'audio'])
def media_broadcast(msg):
    cid = msg.chat.id
    if cid == ADMIN_ID and user_states.get(cid) == "broadcast":
        user_states[cid] = "general"
        sent = 0
        for uid in list(users_db.keys()):
            try:
                bot.copy_message(int(uid), cid, msg.message_id)
                sent += 1
                time.sleep(0.05)
            except Exception:
                pass
        bot.send_message(cid, f"✅ Xabar {sent} ta obunachiga muvaffaqiyatli yuborildi!", reply_markup=admin_menu())

@bot.message_handler(content_types=['text'])
def text_cmd(msg):
    cid = msg.chat.id
    t = msg.text
    str_id = str(cid)
    
    if str_id not in users_db:
        name = msg.from_user.first_name or "Noma'lum"
        uname = f"@{msg.from_user.username}" if msg.from_user.username else "yo'q"
        users_db[str_id] = {"name": name, "username": uname}
        save_users()

    user_stats.setdefault(cid, {"txt": 0, "voc": 0, "wrd": 0})

    if cid == ADMIN_ID:
        if t == "👑 Admin Panel":
            user_states[cid] = "general"
            bot.send_message(cid, "👑 Admin boshqaruv paneliga xush kelibsiz!", reply_markup=admin_menu())
            return
        elif t == "🔙 Asosiy menyu":
            user_states[cid] = "general"
            bot.send_message(cid, "Asosiy menyuga qaytdingiz:", reply_markup=get_menu(cid))
            return
        elif t == "👥 Obunachilar soni":
            bot.send_message(cid, f"📊 Botingizdagi jami obunachilar soni: {len(users_db)} ta")
            return
        elif t == "📋 Obunachilar ro'yxati":
            if not users_db:
                bot.send_message(cid, "Hozircha obunachilar yo'q.")
                return
            lines = ["📋 Oxirgi obunachilar ro'yxati:\n"]
            for i, (uid, info) in enumerate(list(users_db.items())[-30:], 1):
                lines.append(f"{i}. {info['name']} ({info['username']}) - ID: {uid}")
            bot.send_message(cid, "\n".join(lines))
            return
        elif t == "📢 Hammaga xabar yuborish":
            user_states[cid] = "broadcast"
            bot.send_message(cid, "📢 Barcha obunachilarga yubormoqchi bo'lgan xabaringizni (matn, rasm yoki video) yozing.\nBekor qilish uchun '🔙 Asosiy menyu' ni bosing.")
            return
        elif user_states.get(cid) == "broadcast":
            user_states[cid] = "general"
            sent = 0
            for uid in list(users_db.keys()):
                try:
                    bot.send_message(int(uid), t)
                    sent += 1
                    time.sleep(0.05)
                except Exception:
                    pass
            bot.send_message(cid, f"✅ Xabar {sent} ta obunachiga yetkazildi!", reply_markup=admin_menu())
            return

    if t == "🌐 Tarjima qilish":
        user_states[cid] = "tr"
        bot.send_message(cid, "Inglizcha yoki o'zbekcha matn yuboring:")
        return
    elif t == "📝 Matn tekshirish":
        user_states[cid] = "chk"
        bot.send_message(cid, "Tekshirish uchun inglizcha matn yuboring:")
        return
    elif t == "❓ Savol-Javob":
        user_states[cid] = "qa"
        bot.send_message(cid, "Ingliz tili bo'yicha savolingizni yozing:")
        return
    elif t == "🎙 Speaking tahlili":
        bot.send_message(cid, "Inglizcha ovozli xabar (Voice) yuboring!")
        return
    elif t == "📚 Kun so'zi":
        user_stats[cid]["wrd"] += 1
        w, m, ex = random.choice(VOCAB)
        bot.send_message(cid, f"So'z: {w}\nMa'nosi: {m}\nMisol: {ex}")
        return
    elif t == "💡 Grammatika":
        bot.send_message(cid, random.choice(RULES))
        return
    elif t == "📊 Statistika":
        s = user_stats[cid]
        bot.send_message(cid, f"Matnlar: {s['txt']}\nOvozlar: {s['voc']}\nSo'zlar: {s['wrd']}")
        return
    elif t == "ℹ️ Yordam":
        bot.send_message(cid, "Tugmalardan birini bosing va matn yoki ovoz yuboring.")
        return

    user_stats[cid]["txt"] += 1
    st = user_states.get(cid, "general")
    wait = bot.reply_to(msg, "O'ylanmoqda...")

    if st == "tr":
        p = "Translate between English and Uzbek accurately."
    elif st == "chk":
        p = "Check English grammar errors and explain clearly in Uzbek."
    elif st == "qa":
        p = "Answer this English learning question clearly in Uzbek."
    else:
        p = "You are a helpful English teacher. Answer in Uzbek."

    ans = ask_ai(p, t)
    bot.edit_message_text(ans, cid, wait.message_id)

if __name__ == "__main__":
    try:
        bot.remove_webhook()
    except Exception:
        pass
    while True:
        try:
            bot.polling(none_stop=True, timeout=60)
        except Exception:
            time.sleep(3)
```
