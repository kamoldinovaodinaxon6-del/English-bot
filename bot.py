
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
user_placement = {}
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

LEVEL_VOCAB = {
    "A1": [
        ("Apple", "Olma", "I eat a red apple every morning."),
        ("Happy", "Xursand", "She is very happy today."),
        ("Friend", "Do'st", "He is my best friend."),
        ("Water", "Suv", "Please give me a glass of water."),
        ("Book", "Kitob", "This is an interesting book.")
    ],
    "A2": [
        ("Journey", "Sayohat", "We had a long journey by train."),
        ("Improve", "Yaxshilamoq", "I want to improve my English."),
        ("Weather", "Ob-havo", "The weather is sunny today."),
        ("Decision", "Qaror", "It was a good decision."),
        ("Crowded", "Gavjum", "The bus was very crowded.")
    ],
    "B1": [
        ("Achieve", "Erishmoq", "You can achieve your goals with hard work."),
        ("Environment", "Atrof-muhit", "We must protect the environment."),
        ("Opportunity", "Imkoniyat", "This job is a great opportunity."),
        ("Reliable", "Ishonchli", "She is a very reliable colleague."),
        ("Challenge", "Qiyinchilik / Sinov", "Learning a language is a fun challenge.")
    ],
    "B2": [
        ("Significant", "Muhim / Sezilarli", "There is a significant change in the plan."),
        ("Inevitable", "Muqarrar", "Change is an inevitable part of life."),
        ("Elaborate", "Batafsil tushuntirmoq", "Could you elaborate on that idea?"),
        ("Resilient", "Matonatli", "Children are often very resilient."),
        ("Substantial", "Salmoqli / Katta", "They made substantial progress.")
    ],
    "C1": [
        ("Ubiquitous", "Hamma joyda uchraydigan", "Smartphones have become ubiquitous."),
        ("Meticulous", "O'ta sinchkov va mas'uliyatli", "He is meticulous about every detail."),
        ("Ameliorate", "Yaxshilamoq / Yengillashtirmoq", "New policies aim to ameliorate poverty."),
        ("Ephemeral", "O'tkinchi / Qisqa muddatli", "Fame in social media is often ephemeral."),
        ("Pragmatic", "Amaliy / Realist", "We need a pragmatic approach to this problem.")
    ]
}

PLACEMENT_QUESTIONS = [
    {"lvl": "A1", "q": "1/6 [A1]: She ___ a student.", "opts": ["am", "is", "are", "be"], "ans": 1},
    {"lvl": "A2", "q": "2/6 [A2]: We ___ to Tashkent yesterday.", "opts": ["go", "went", "gone", "going"], "ans": 1},
    {"lvl": "B1", "q": "3/6 [B1]: I have lived here ___ five years.", "opts": ["since", "for", "during", "from"], "ans": 1},
    {"lvl": "B1", "q": "4/6 [B1]: If I ___ enough money, I would buy a car.", "opts": ["have", "had", "will have", "having"], "ans": 1},
    {"lvl": "B2", "q": "5/6 [B2]: By next year, she ___ her university degree.", "opts": ["will finish", "will have finished", "finished", "finishes"], "ans": 1},
    {"lvl": "C1", "q": "6/6 [C1]: Hardly ___ the house when it started pouring.", "opts": ["I had left", "had I left", "I left", "did I left"], "ans": 1}
]

RULES = [
    "Used to vs Be used to:\nI used to swim - Ilgari suzardim.\nI am used to swimming - Suzishga ko'nikkanman.",
    "Present Perfect (Have/Has + V3):\nNatijasi hozir muhim bo'lgan o'tgan ish.\nMisol: I have lost my key.",
    "First Conditional:\nIf + Present Simple, Will + Verb.\nMisol: If it rains, I will stay home."
]

FALLBACK_QUIZZES = {
    "A1": [{"q": "They ___ my friends.", "opts": ["is", "am", "are", "be"], "ans": 2}],
    "A2": [{"q": "She ___ to London last year.", "opts": ["go", "went", "gone", "going"], "ans": 1}],
    "B1": [{"q": "He is interested ___ learning English.", "opts": ["on", "at", "in", "for"], "ans": 2}],
    "B2": [{"q": "Neither John nor his friends ___ coming.", "opts": ["is", "are", "was", "be"], "ans": 1}],
    "C1": [{"q": "Not only ___ late, but he also forgot his notes.", "opts": ["he was", "was he", "he is", "is he"], "ans": 1}]
}

def calc_level_by_score(score):
    if score >= 500:
        return "C1"
    elif score >= 300:
        return "B2"
    elif score >= 150:
        return "B1"
    elif score >= 50:
        return "A2"
    return "A1"

def level_min_score(lvl):
    return {"A1": 0, "A2": 50, "B1": 150, "B2": 300, "C1": 500}.get(lvl, 0)

def ensure_user(uid, name="Foydalanuvchi", uname="yo'q"):
    sid = str(uid)
    if sid not in users_db:
        users_db[sid] = {
            "name": name,
            "username": uname,
            "score": 0,
            "level": "A1",
            "refs": 0,
            "txt": 0,
            "voc": 0
        }
        save_data()
        return True
    if "level" not in users_db[sid]:
        users_db[sid]["level"] = calc_level_by_score(users_db[sid].get("score", 0))
    return False

def add_points(uid, pts):
    sid = str(uid)
    ensure_user(uid)
    old_lvl = users_db[sid].get("level", "A1")
    users_db[sid]["score"] += pts
    new_lvl = calc_level_by_score(users_db[sid]["score"])
    order = ["A1", "A2", "B1", "B2", "C1"]
    if order.index(new_lvl) > order.index(old_lvl):
        users_db[sid]["level"] = new_lvl
        save_data()
        try:
            bot.send_message(uid, f"🎊 TABRIKLAYMIZ! Sizning darajangiz ko'tarildi: {old_lvl} ➡️ {new_lvl}!\nEndi so'zlar va testlar {new_lvl} darajasida beriladi!")
        except Exception:
            pass
    else:
        save_data()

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
    m.add("🧭 Darajani aniqlash", "📚 Kun so'zi")
    m.add("🎯 Quiz Test", "🏆 Top 10 Reyting")
    m.add("🌐 Tarjima qilish", "📝 Matn tekshirish")
    m.add("🗣 AI Suhbatdosh", "📄 IELTS Writing")
    m.add("🎙 Speaking tahlili", "💡 Grammatika")
    m.add("🤝 Do'stni taklif qilish", "📊 Statistika")
    m.add("ℹ️ Yordam")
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
            "temperature": 0.65
        }
        try:
            r = requests.post(url, json=data, headers=headers, timeout=15)
            if r.status_code == 200:
                return r.json()['choices'][0]['message']['content']
        except Exception:
            continue
    return None

def generate_ai_quiz(lvl):
    prompt = (
        f"Generate 1 unique multiple-choice English grammar or vocabulary question strictly for CEFR level {lvl}. "
        "Return ONLY valid JSON without markdown fences: "
        '{"q": "question text", "opts": ["opt1", "opt2", "opt3", "opt4"], "ans": 0}'
    )
    raw = ask_ai("You are a JSON quiz generator. Output strictly raw JSON.", prompt)
    if raw:
        try:
            clean = raw.strip()
            if "```" in clean:
                clean = clean.split("```")[1].replace("json", "").strip()
            data = json.loads(clean)
            if "q" in data and len(data.get("opts", [])) == 4 and isinstance(data.get("ans"), int):
                return data
        except Exception:
            pass
    return random.choice(FALLBACK_QUIZZES.get(lvl, FALLBACK_QUIZZES["A1"]))

def send_quiz(cid):
    ensure_user(cid)
    lvl = users_db[str(cid)].get("level", "A1")
    q = generate_ai_quiz(lvl)
    user_quiz[cid] = {"ans": q["ans"], "correct_text": q["opts"][q["ans"]]}
    mk = types.InlineKeyboardMarkup(row_width=2)
    btns = [types.InlineKeyboardButton(opt, callback_data=f"qz_{i}") for i, opt in enumerate(q["opts"])]
    mk.add(*btns)
    bot.send_message(cid, f"🎯 Tezkor Test [Daraja: {lvl}] (+10 ball):\n\n❓ {q['q']}", reply_markup=mk)

def start_placement(cid):
    user_placement[cid] = {"step": 0, "correct": 0}
    send_placement_step(cid)

def send_placement_step(cid):
    st = user_placement.get(cid)
    if not st:
        return
    idx = st["step"]
    if idx >= len(PLACEMENT_QUESTIONS):
        c = st["correct"]
        if c <= 1:
            lvl = "A1"
        elif c == 2:
            lvl = "A2"
        elif c <= 4:
            lvl = "B1"
        elif c == 5:
            lvl = "B2"
        else:
            lvl = "C1"
        ensure_user(cid)
        users_db[str(cid)]["level"] = lvl
        if users_db[str(cid)]["score"] < level_min_score(lvl):
            users_db[str(cid)]["score"] = level_min_score(lvl)
        save_data()
        user_placement[cid] = None
        bot.send_message(
            cid,
            f"🎓 Darajani aniqlash testi yakunlandi!\n\n✅ To'g'ri javoblar: {c} / 6\n🏅 Sizning ingliz tili darajangiz: {lvl}\n\nEndi '📚 Kun so'zi' va '🎯 Quiz Test' bo'limlari aynan {lvl} darajasiga moslab beriladi!"
        )
        return

    q = PLACEMENT_QUESTIONS[idx]
    mk = types.InlineKeyboardMarkup(row_width=2)
    btns = [types.InlineKeyboardButton(opt, callback_data=f"pl_{i}") for i, opt in enumerate(q["opts"])]
    mk.add(*btns)
    bot.send_message(cid, f"🧭 Darajani aniqlash testi:\n\n❓ {q['q']}", reply_markup=mk)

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
                add_points(int(ref_id), 20)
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
    lvl = users_db[str(cid)].get("level", "A1")
    bot.send_message(
        cid,
        f"Salom, {name}! Super AI Ingliz tili ustozingizga xush kelibsiz! 🎓\n\n🏅 Hozirgi darajangiz: {lvl}\n💡 Darajangizni bilish uchun '🧭 Darajani aniqlash' tugmasini bosing yoki A1 dan boshlab o'rganishni davom ettiring!",
        reply_markup=get_menu(cid)
    )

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
        bot.answer_callback_query(call.id)
        chosen = int(data.split("_")[1])
        q_info = user_quiz.get(cid)
        if not q_info:
            bot.send_message(cid, "Yangi test boshlash uchun '🎯 Quiz Test' tugmasini bosing.")
            return
        user_quiz[cid] = None
        correct = q_info["ans"]
        c_text = q_info["correct_text"]
        if chosen == correct:
            bot.edit_message_text(f"{call.message.text}\n\n✅ To'g'ri javob: {c_text} (+10 ball)", cid, call.message.message_id)
            add_points(cid, 10)
        else:
            bot.edit_message_text(f"{call.message.text}\n\n❌ Noto'g'ri! To'g'ri javob: {c_text}", cid, call.message.message_id)
        send_quiz(cid)

    elif data.startswith("pl_"):
        bot.answer_callback_query(call.id)
        chosen = int(data.split("_")[1])
        st = user_placement.get(cid)
        if not st:
            bot.send_message(cid, "Testni qayta boshlash uchun '🧭 Darajani aniqlash' tugmasini bosing.")
            return
        idx = st["step"]
        q = PLACEMENT_QUESTIONS[idx]
        c_text = q["opts"][q["ans"]]
        if chosen == q["ans"]:
            st["correct"] += 1
            bot.edit_message_text(f"{call.message.text}\n\n✅ To'g'ri: {c_text}", cid, call.message.message_id)
        else:
            bot.edit_message_text(f"{call.message.text}\n\n❌ Xato (To'g'risi: {c_text})", cid, call.message.message_id)
        st["step"] += 1
        send_placement_step(cid)

@bot.message_handler(content_types=['voice'])
def voice_cmd(msg):
    cid = msg.chat.id
    if not check_sub(cid):
        ask_sub_msg(cid)
        return
    ensure_user(cid)
    users_db[str(cid)]["voc"] += 1
    add_points(cid, 5)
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
            ans = ask_ai("Analyze this English spoken sentence and give friendly feedback in Uzbek.", said) or "Ajoyib talaffuz!"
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
    t = msg.text.strip()
    name = msg.from_user.first_name or "Noma'lum"
    uname = f"@{msg.from_user.username}" if msg.from_user.username else "yo'q"
    ensure_user(cid, name, uname)

    if cid == ADMIN_ID:
        if "Admin Panel" in t:
            user_states[cid] = "general"
            bot.send_message(cid, "👑 Admin boshqaruv paneli:", reply_markup=admin_menu())
            return
        elif "Asosiy menyu" in t:
            user_states[cid] = "general"
            bot.send_message(cid, "Asosiy menyu:", reply_markup=get_menu(cid))
            return
        elif "Obunachilar soni" in t:
            bot.send_message(cid, f"📊 Jami obunachilar: {len(users_db)} ta")
            return
        elif "Obunachilar ro'yxati" in t:
            lines = ["📋 Oxirgi obunachilar:\n"]
            for i, (uid, info) in enumerate(list(users_db.items())[-30:], 1):
                lines.append(f"{i}. {info['name']} ({info['username']}) | {info.get('level','A1')} | ⭐ {info.get('score',0)}")
            bot.send_message(cid, "\n".join(lines))
            return
        elif "Hammaga xabar yuborish" in t:
            user_states[cid] = "broadcast"
            bot.send_message(cid, "📢 Hammaga yuboriladigan matn, rasm yoki videoni yuboring:")
            return
        elif "Majburiy obuna" in t:
            user_states[cid] = "set_channel"
            curr = config_db.get("req_channel") or "O'rnatilmagan"
            bot.send_message(cid, f"Hozirgi majburiy kanal: {curr}\n\nYangi kanal username ni yuboring (masalan: @ingliz_tili).\nO'chirish uchun '0' yuboring:")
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

    if "Darajani aniqlash" in t:
        start_placement(cid)
        return
    elif "Tarjima qilish" in t:
        user_states[cid] = "tr"
        bot.send_message(cid, "🌐 Tarjima rejimi yoqildi!\nInglizcha yoki o'zbekcha matn yuboring:")
        return
    elif "Matn tekshirish" in t:
        user_states[cid] = "chk"
        bot.send_message(cid, "📝 Matn tekshirish rejimi yoqildi!\nTekshirish uchun inglizcha matn yuboring:")
        return
    elif "AI Suhbatdosh" in t:
        user_states[cid] = "chat"
        bot.send_message(cid, "🗣 AI Suhbatdosh yoqildi!\nHello! Let's talk in English! How are you today?")
        return
    elif "IELTS Writing" in t:
        user_states[cid] = "ielts"
        bot.send_message(cid, "📄 IELTS Writing rejimi yoqildi!\nInshoingizni (Essay) yuboring, men unga ball qo'yib tahlil qilaman:")
        return
    elif "Quiz Test" in t:
        send_quiz(cid)
        return
    elif "Top 10 Reyting" in t:
        sorted_u = sorted(users_db.items(), key=lambda x: x[1].get("score", 0), reverse=True)[:10]
        res = ["🏆 Eng faol Top 10 o'quvchi:\n"]
        for i, (uid, info) in enumerate(sorted_u, 1):
            res.append(f"{i}. {info['name']} [{info.get('level','A1')}] — ⭐ {info.get('score', 0)} ball")
        bot.send_message(cid, "\n".join(res))
        return
    elif "Speaking tahlili" in t:
        bot.send_message(cid, "🎙 Inglizcha ovozli xabar (Voice) yuboring!")
        return
    elif "Kun so'zi" in t:
        lvl = users_db[str(cid)].get("level", "A1")
        ai_word = ask_ai(
            f"Give 1 useful English vocabulary word strictly for CEFR level {lvl} with Uzbek translation and 1 simple example sentence. Format cleanly in Uzbek.",
            f"Give me one {lvl} level English word."
        )
        if ai_word:
            add_points(cid, 3)
            bot.send_message(cid, f"📚 Kun so'zi [Daraja: {lvl}] (+3 ball):\n\n{ai_word}")
        else:
            w, m, ex = random.choice(LEVEL_VOCAB.get(lvl, LEVEL_VOCAB["A1"]))
            add_points(cid, 3)
            bot.send_message(cid, f"📚 Kun so'zi [Daraja: {lvl}] (+3 ball):\n\n🇬🇧 So'z: {w}\n🇺🇿 Ma'nosi: {m}\n💡 Misol: {ex}")
        return
    elif "Grammatika" in t:
        bot.send_message(cid, random.choice(RULES))
        return
    elif "Do'stni taklif qilish" in t:
        link = f"https://t.me/{BOT_USERNAME}?start={cid}"
        refs = users_db[str(cid)].get("refs", 0)
        bot.send_message(cid, f"🤝 Do'stlaringizni taklif qiling va har bir do'stingiz uchun +20 ball oling!\n\n🔗 Sizning taklif havolangiz:\n{link}\n\n👥 Taklif qilgan do'stlaringiz: {refs} ta")
        return
    elif "Statistika" in t:
        u = users_db[str(cid)]
        lvl = u.get("level", "A1")
        sc = u.get("score", 0)
        bot.send_message(
            cid,
            f"📊 Sizning natijalaringiz:\n\n🏅 Darajangiz: {lvl}\n⭐ Umumiy ball: {sc}\n📝 Matnlar: {u.get('txt', 0)}\n🎙 Ovozlar: {u.get('voc', 0)}\n🤝 Takliflar: {u.get('refs', 0)}\n\n📈 Keyingi darajalar:\nA1 (0+) ➡️ A2 (50+) ➡️ B1 (150+) ➡️ B2 (300+) ➡️ C1 (500+)"
        )
        return
    elif "Yordam" in t:
        bot.send_message(cid, "ℹ️ Avval '🧭 Darajani aniqlash' orqali darajangizni biling. So'zlar va testlar A1 dan C1 gacha bilimingiz oshgani sari murakkablashib boradi!")
        return

    users_db[str(cid)]["txt"] += 1
    add_points(cid, 2)
    st = user_states.get(cid, "general")
    wait = bot.reply_to(msg, "🤔 O'ylanmoqda...")

    if st == "tr":
        header = "🌐 Tarjima:\n\n"
        p = "Translate the user's text accurately between English and Uzbek. If it is in Uzbek, translate to natural English. If it is in English, translate to natural Uzbek. Just translate clearly."
    elif st == "chk":
        header = "📝 Matn tahlili:\n\n"
        p = "Check English grammar errors, provide the corrected English sentence, and explain in Uzbek."
    elif st == "chat":
        header = "🗣 AI Suhbatdosh:\n\n"
        p = "You are a friendly native English speaker chatting with a student. Reply naturally in English (2-3 sentences), keep the conversation going, and if they made a big grammar mistake, gently add a tiny tip in Uzbek at the bottom."
    elif st == "ielts":
        header = "📄 IELTS Writing Tahlili:\n\n"
        p = "You are an official IELTS Writing examiner. Evaluate the user's essay, give an estimated Band Score (e.g., Band 6.5), and explain Strengths, Weaknesses, and Improved Vocabulary strictly in Uzbek."
    else:
        header = "🎓 AI Ustoz:\n\n"
        p = "You are a helpful English teacher. Answer in Uzbek."

    ans = ask_ai(p, t) or "AI band, 5 soniyadan keyin qayta yozing."
    bot.edit_message_text(f"{header}{ans}", cid, wait.message_id)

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
