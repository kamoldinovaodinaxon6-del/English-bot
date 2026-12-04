
import telebot
from telebot import types
import requests
import time
import random
import os
import json
import io
from gtts import gTTS
from threading import Thread
from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return "Super AI Bot 24/7 ishlamoqda!"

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
BOT_USERNAME = bot.get_me().username

user_states = {}
user_quiz = {}
tts_cache = {}
users_db = {}
config_db = {"req_channel": ""}

DB_FILE = "users_super.json"
CFG_FILE = "config_super.json"

def load_data():
    global users_db, config_db
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                users_db = json.load(f)
        except Exception:
            users_db = {}
    if os.path.exists(CFG_FILE):
        try:
            with open(CFG_FILE, "r", encoding="utf-8") as f:
                config_db = json.load(f)
        except Exception:
            config_db = {"req_channel": ""}

def save_data():
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(users_db, f, ensure_ascii=False, indent=2)
        with open(CFG_FILE, "w", encoding="utf-8") as f:
            json.dump(config_db, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

load_data()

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

QUIZZES = [
    {"q": "She ___ to London last year.", "opts": ["go", "went", "gone", "going"], "ans": 1},
    {"q": "I have lived here ___ 2020.", "opts": ["for", "since", "in", "at"], "ans": 1},
    {"q": "If it ___, we will stay at home.", "opts": ["rain", "rains", "rained", "will rain"], "ans": 1},
    {"q": "'Ubiquitous' so'zining ma'nosi nima?", "opts": ["Kamdan-kam", "Hamma joyda uchraydigan", "Qiyin", "Tezkor"], "ans": 1},
    {"q": "He is interested ___ learning English.", "opts": ["on", "at", "in", "for"], "ans": 2},
    {"q": "Neither John nor his friends ___ coming.", "opts": ["is", "are", "was", "be"], "ans": 1}
]

def ensure_user(uid, name="Foydalanuvchi", uname="yo'q"):
    sid = str(uid)
    if sid not in users_db:
        users_db[sid] = {
            "name": name,
            "username": uname,
            "score": 0,
            "refs": 0,
            "txt": 0,
            "voc": 0
        }
        save_data()
        return True
    return False

def check_sub(uid):
    ch = config_db.get("req_channel", "").strip()
    if not ch or uid == ADMIN_ID:
        return True
    try:
        member = bot.get_chat_member(ch, uid)
        return member.status in ["member", "administrator", "creator"]
    except Exception:
        return True

def ask_sub_msg(cid):
    ch = config_db.get("req_channel", "").strip()
    clean_ch = ch.replace("@", "")
    mk = types.InlineKeyboardMarkup()
    mk.add(types.InlineKeyboardButton("📢 Kanalga a'zo bo'lish", url=f"https://t.me/{clean_ch}"))
    mk.add(types.InlineKeyboardButton("✅ Tekshirish", callback_data="check_sub"))
    bot.send_message(
        cid,
        f"⚠️ Botdan foydalanish uchun avval homiy kanalimizga ({ch}) a'zo bo'ling va '✅ Tekshirish' tugmasini bosing!",
        reply_markup=mk
    )

def get_menu(cid):
    m = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    m.add("🌐 Tarjima qilish", "📝 Matn tekshirish")
    m.add("🗣 AI Suhbatdosh", "📄 IELTS Writing")
    m.add("🎯 Quiz Test", "🏆 Top 10 Reyting")
    m.add("🎙 Speaking tahlili", "📚 Kun so'zi")
    m.add("💡 Grammatika", "🤝 Do'stni taklif qilish")
    m.add("📊 Statistika", "ℹ️ Yordam")
    if cid == ADMIN_ID:
        m.add("👑 Admin Panel")
    return m

def admin_menu():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    m.add("👥 Obunachilar soni", "📋 Obunachilar ro'yxati")
    m.add("📢 Hammaga xabar yuborish", "🔗 Majburiy obuna")
    m.add("🔙 Asosiy menyu")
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
            "temperature": 0.4
        }
        try:
            r = requests.post(url, json=data, headers=headers, timeout=15)
            if r.status_code == 200:
                return r.json()['choices'][0]['message']['content']
        except Exception:
            continue
    return "AI band, 5 soniyadan keyin qayta yozing."

def send_voice_tts(cid, eng_text):
    try:
        tts = gTTS(text=eng_text[:400], lang='en')
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        bot.send_voice(cid, fp, caption="🔊 Inglizcha talaffuzi")
    except Exception:
        bot.send_message(cid, "⚠️ Ovoz yaratishda xatolik yuz berdi.")

def send_quiz(cid):
    q = random.choice(QUIZZES)
    user_quiz[cid] = q["ans"]
    mk = types.InlineKeyboardMarkup(row_width=2)
    btns = [types.InlineKeyboardButton(opt, callback_data=f"qz_{i}") for i, opt in enumerate(q["opts"])]
    mk.add(*btns)
    bot.send_message(cid, f"🎯 **Tezkor Test (+10 ball):**\n\n❓ {q['q']}", reply_markup=mk, parse_mode="Markdown")

@bot.message_handler(commands=['start'])
def start_cmd(msg):
    cid = msg.chat.id
    parts = msg.text.split()
    name = msg.from_user.first_name or "Noma'lum"
    uname = f"@{msg.from_user.username}" if msg.from_user.username else "yo'q"
    is_new = ensure_user(cid, name, uname)

    if is_new:
        if len(parts) > 1 and parts[1].isdigit():
            ref_id = parts[1]
            if ref_id in users_db and ref_id != str(cid):
                users_db[ref_id]["refs"] += 1
                users_db[ref_id]["score"] += 20
                save_data()
                try:
                    bot.send_message(int(ref_id), "🎉 Tabriklaymiz! Do'stingiz sizning havolangiz orqali qo'shildi (+20 ball)!")
                except Exception:
                    pass
        if cid != ADMIN_ID:
            try:
                bot.send_message(ADMIN_ID, f"🔔 Yangi obunachi: {name} ({uname})\n📊 Jami: {len(users_db)} ta")
            except Exception:
                pass

    if not check_sub(cid):
        ask_sub_msg(cid)
        return

    user_states[cid] = "general"
    bot.send_message(cid, "Salom! Super AI Ingliz tili ustozingizga xush kelibsiz! 🎓\nBo'limlardan birini tanlang:", reply_markup=get_menu(cid))

@bot.callback_query_handler(func=lambda call: True)
def callbacks(call):
    cid = call.message.chat.id
    data = call.data

    if data == "check_sub":
        if check_sub(cid):
            bot.delete_message(cid, call.message.message_id)
            bot.send_message(cid, "✅ Obuna tasdiqlandi! Endi botdan bemalol foydalanishingiz mumkin:", reply_markup=get_menu(cid))
        else:
            bot.answer_callback_query(call.id, "❌ Siz hali kanalga a'zo bo'lmadingiz!", show_alert=True)

    elif data.startswith("qz_"):
        chosen = int(data.split("_")[1])
        correct = user_quiz.get(cid, -1)
        if correct == -1:
            bot.answer_callback_query(call.id, "Bu test eskirgan.")
            return
        user_quiz[cid] = -1
        ensure_user(cid)
        if chosen == correct:
            users_db[str(cid)]["score"] += 10
            save_data()
            bot.edit_message_text(f"{call.message.text}\n\n✅ **To'g'ri javob!** (+10 ball)", cid, call.message.message_id, parse_mode="Markdown")
        else:
            bot.edit_message_text(f"{call.message.text}\n\n❌ **Noto'g'ri!** Keyingi safar albatta topasiz.", cid, call.message.message_id, parse_mode="Markdown")
        send_quiz(cid)

    elif data.startswith("tts_"):
        tid = data.split("_")[1]
        eng_txt = tts_cache.get(tid)
        if eng_txt:
            bot.answer_callback_query(call.id, "🔊 Ovoz tayyorlanmoqda...")
            send_voice_tts(cid, eng_txt)
        else:
            bot.answer_callback_query(call.id, "Matn topilmadi.")

@bot.message_handler(content_types=['voice'])
def voice_cmd(msg):
    cid = msg.chat.id
    if not check_sub(cid):
        ask_sub_msg(cid)
        return
    ensure_user(cid)
    users_db[str(cid)]["voc"] += 1
    users_db[str(cid)]["score"] += 5
    save_data()
    wait = bot.reply_to(msg, "🎙 Ovoz tahlil qilinmoqda...")
    try:
        f_info = bot.get_file(msg.voice.file_id)
        f_url = f"https://api.telegram.org/file/bot{TOKEN}/{f_info.file_path}"
        audio = requests.get(f_url, timeout=15).content
        files = {'file': ('s.ogg', audio, 'audio/ogg'), 'model': (None, 'whisper-large-v3-turbo')}
        headers = {"Authorization": f"Bearer {GROQ_KEY}"}
        r = requests.post("https://api.groq.com/openai/v1/audio/transcriptions", headers=headers, files=files, timeout=20)
        if r.status_code == 200:
            said = r.json().get('text', '')
            ans = ask_ai("Analyze this English spoken sentence and give friendly feedback in Uzbek.", said)
            bot.edit_message_text(f"🎙 Siz aytdingiz: {said}\n\n{ans}\n\n(+5 ball)", cid, wait.message_id)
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
        bot.send_message(cid, f"✅ Xabar {sent} ta obunachiga yuborildi!", reply_markup=admin_menu())

@bot.message_handler(content_types=['text'])
def text_cmd(msg):
    cid = msg.chat.id
    t = msg.text
    name = msg.from_user.first_name or "Noma'lum"
    uname = f"@{msg.from_user.username}" if msg.from_user.username else "yo'q"
    ensure_user(cid, name, uname)

    if cid == ADMIN_ID:
        if t == "👑 Admin Panel":
            user_states[cid] = "general"
            bot.send_message(cid, "👑 Admin boshqaruv paneli:", reply_markup=admin_menu())
            return
        elif t == "🔙 Asosiy menyu":
            user_states[cid] = "general"
            bot.send_message(cid, "Asosiy menyu:", reply_markup=get_menu(cid))
            return
        elif t == "👥 Obunachilar soni":
            bot.send_message(cid, f"📊 Jami obunachilar: {len(users_db)} ta")
            return
        elif t == "📋 Obunachilar ro'yxati":
            lines = ["📋 Oxirgi obunachilar:\n"]
            for i, (uid, info) in enumerate(list(users_db.items())[-30:], 1):
                lines.append(f"{i}. {info['name']} ({info['username']}) | ⭐ {info.get('score',0)}")
            bot.send_message(cid, "\n".join(lines))
            return
        elif t == "📢 Hammaga xabar yuborish":
            user_states[cid] = "broadcast"
            bot.send_message(cid, "📢 Hammaga yuboriladigan matn, rasm yoki videoni yuboring:")
            return
        elif t == "🔗 Majburiy obuna":
            user_states[cid] = "set_channel"
            curr = config_db.get("req_channel") or "O'rnatilmagan"
            bot.send_message(cid, f"Hozirgi majburiy kanal: {curr}\n\nYangi kanal username ni yuboring (masalan: @ingliz_tili).\nO'chirish uchun '0' yuboring (Botni kanalga Admin qilishni unutmang!):")
            return
        elif user_states.get(cid) == "set_channel":
            user_states[cid] = "general"
            if t == "0":
                config_db["req_channel"] = ""
                save_data()
                bot.send_message(cid, "✅ Majburiy obuna o'chirildi!", reply_markup=admin_menu())
            else:
                ch = t if t.startswith("@") else f"@{t}"
                config_db["req_channel"] = ch
                save_data()
                bot.send_message(cid, f"✅ Majburiy kanal {ch} etib belgilandi! Botni shu kanalga Admin qiling.", reply_markup=admin_menu())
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

    if not check_sub(cid):
        ask_sub_msg(cid)
        return

    if t == "🌐 Tarjima qilish":
        user_states[cid] = "tr"
        bot.send_message(cid, "🌐 Inglizcha yoki o'zbekcha matn yuboring:")
        return
    elif t == "📝 Matn tekshirish":
        user_states[cid] = "chk"
        bot.send_message(cid, "📝 Tekshirish uchun inglizcha matn yuboring:")
        return
    elif t == "🗣 AI Suhbatdosh":
        user_states[cid] = "chat"
        bot.send_message(cid, "🗣 Hello! I am your English conversation partner. Let's talk in English! How are you today?")
        return
    elif t == "📄 IELTS Writing":
        user_states[cid] = "ielts"
        bot.send_message(cid, "📄 IELTS yoki CEFR inshoingizni (Essay) yuboring, men unga ball qo'yib tahlil qilaman:")
        return
    elif t == "🎯 Quiz Test":
        send_quiz(cid)
        return
    elif t == "🏆 Top 10 Reyting":
        sorted_u = sorted(users_db.items(), key=lambda x: x[1].get("score", 0), reverse=True)[:10]
        res = ["🏆 **Eng faol Top 10 o'quvchi:**\n"]
        for i, (uid, info) in enumerate(sorted_u, 1):
            res.append(f"{i}. {info['name']} — ⭐ {info.get('score', 0)} ball")
        bot.send_message(cid, "\n".join(res), parse_mode="Markdown")
        return
    elif t == "🎙 Speaking tahlili":
        bot.send_message(cid, "🎙 Inglizcha ovozli xabar (Voice) yuboring!")
        return
    elif t == "📚 Kun so'zi":
        w, m, ex = random.choice(VOCAB)
        tid = str(random.randint(10000, 99999))
        tts_cache[tid] = f"{w}. {ex}"
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton("🔊 Talaffuzini eshitish", callback_data=f"tts_{tid}"))
        bot.send_message(cid, f"📚 **So'z:** {w}\n🇺🇿 **Ma'nosi:** {m}\n💡 **Misol:** {ex}", reply_markup=mk, parse_mode="Markdown")
        return
    elif t == "💡 Grammatika":
        bot.send_message(cid, random.choice(RULES))
        return
    elif t == "🤝 Do'stni taklif qilish":
        link = f"https://t.me/{BOT_USERNAME}?start={cid}"
        refs = users_db[str(cid)].get("refs", 0)
        bot.send_message(cid, f"🤝 Do'stlaringizni taklif qiling va har bir do'stingiz uchun **+20 ball** oling!\n\n🔗 Sizning taklif havolangiz:\n{link}\n\n👥 Taklif qilgan do'stlaringiz: {refs} ta", parse_mode="Markdown")
        return
    elif t == "📊 Statistika":
        u = users_db[str(cid)]
        bot.send_message(cid, f"📊 **Sizning natijalaringiz:**\n\n⭐ Umumiy ball: {u.get('score', 0)}\n📝 Matnlar: {u.get('txt', 0)}\n🎙 Ovozlar: {u.get('voc', 0)}\n🤝 Takliflar: {u.get('refs', 0)}", parse_mode="Markdown")
        return
    elif t == "ℹ️ Yordam":
        bot.send_message(cid, "ℹ️ Menyudan kerakli bo'limni tanlang, testlar yeching, AI bilan suhbatlashing va Reytingda 1-o'ringa chiqing!")
        return

    users_db[str(cid)]["txt"] += 1
    users_db[str(cid)]["score"] += 2
    save_data()
    st = user_states.get(cid, "general")
    wait = bot.reply_to(msg, "🤔 O'ylanmoqda...")

    if st == "tr":
        p = "Translate between English and Uzbek accurately. Put the English translation clearly."
    elif st == "chk":
        p = "Check English grammar errors, provide the corrected English sentence, and explain in Uzbek."
    elif st == "chat":
        p = "You are a friendly native English speaker chatting with a student. Reply naturally in English (2-3 sentences), keep the conversation going, and if they made a big grammar mistake, gently add a tiny tip in Uzbek at the bottom."
    elif st == "ielts":
        p = "You are an official IELTS Writing examiner. Evaluate the user's essay, give an estimated Band Score (e.g., Band 6.5), and explain Strengths, Weaknesses, and Improved Vocabulary strictly in Uzbek."
    else:
        p = "You are a helpful English teacher. Answer in Uzbek."

    ans = ask_ai(p, t)
    tid = str(random.randint(10000, 99999))
    tts_cache[tid] = ans if st == "chat" else t
    mk = types.InlineKeyboardMarkup()
    mk.add(types.InlineKeyboardButton("🔊 Ovozli eshitish", callback_data=f"tts_{tid}"))
    bot.edit_message_text(ans, cid, wait.message_id, reply_markup=mk)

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

Ovozli talaffuz (`gTTS`) ishlashi uchun `requirements.txt` fayliga ham bitta yangi kutubxona qo'shishimiz kerak:

```text:Yangilangan Kutubxonalar:requirements.txt
pyTelegramBotAPI
requests
flask
gTTS
```

### Ishga tushirish uchun 2 ta oddiy qadam:
1. **GitHub'da `requirements.txt` ni yangilang:** 👉 https://github.com/kamoldinovaodinaxon6-del/English-bot/edit/main/requirements.txt — ichiga oxirgi qatorga **`gTTS`** so'zini qo'shib **Commit** qiling.
2. **GitHub'da `bot.py` ni yangilang:** 👉 https://github.com/kamoldinovaodinaxon6-del/English-bot/edit/main/bot.py — ichidagi eski kodni o'chirib, yuqoridagi **Super AI Ingliz Tili Boti** kodini joylashtiring (boshida ```` ```python ```` belgisi qolib ketmasin!) va **Commit** qiling.

Render avtomatik yangilangach, botingizda `/start` bosing — **🎯 Quiz Test**, **🏆 Top 10 Reyting**, **🗣 AI Suhbatdosh**, **📄 IELTS Writing**, **🔊 Ovozli talaffuz**, **🤝 Referal** va Admin Panelingizda **🔗 Majburiy obuna** tugmalari ishga tushadi! 🚀
