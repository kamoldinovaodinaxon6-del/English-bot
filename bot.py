import telebot
from telebot import types
import requests
import urllib.parse
import time
import random
import os
import json
from datetime import datetime, timedelta
from threading import Thread
from flask import Flask

# ==========================================
# 1. RENDER 24/7 KEEP-ALIVE SERVER
# ==========================================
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

# ==========================================
# 2. SOZLAMALAR VA MA'LUMOTLAR BAZASI
# ==========================================
TOKEN = "8857187455:AAFybpyeBIaoURJCU43JLpYLIIWtfCIs8DE"
GROQ_KEY = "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"
ADMIN_ID = 8432068597

bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=4)
BOT_USERNAME = bot.get_me().username

user_states = {}
user_quiz = {}
user_placement = {}
user_scramble = {}
user_tts = {}
user_asked_quizzes = {}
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

# ==========================================
# 3. DARAJA BO'YICHA O'QUV MATERIALLARI
# ==========================================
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
    "A1": [
        {"q": "They ___ my friends.", "opts": ["is", "am", "are", "be"], "ans": 2},
        {"q": "She ___ a red apple every day.", "opts": ["eat", "eats", "eating", "eaten"], "ans": 1},
        {"q": "Where ___ you from?", "opts": ["is", "am", "are", "do"], "ans": 2},
        {"q": "I have ___ book in my bag.", "opts": ["a", "an", "two", "many"], "ans": 0},
        {"q": "He ___ play football on Sundays.", "opts": ["don't", "doesn't", "isn't", "aren't"], "ans": 1}
    ],
    "A2": [
        {"q": "She ___ to London last year.", "opts": ["go", "went", "gone", "going"], "ans": 1},
        {"q": "This book is ___ than that one.", "opts": ["interesting", "more interesting", "most interesting", "interest"], "ans": 1},
        {"q": "We ___ watching TV when he arrived.", "opts": ["was", "were", "are", "is"], "ans": 1},
        {"q": "Have you ___ been to Samarkand?", "opts": ["ever", "never", "yet", "ago"], "ans": 0},
        {"q": "You ___ wear a seatbelt in the car.", "opts": ["must", "can't", "would", "might"], "ans": 0}
    ],
    "B1": [
        {"q": "He is interested ___ learning English.", "opts": ["on", "at", "in", "for"], "ans": 2},
        {"q": "If it rains tomorrow, we ___ at home.", "opts": ["stay", "will stay", "stayed", "would stay"], "ans": 1},
        {"q": "The letter ___ yesterday morning.", "opts": ["sent", "was sent", "is sent", "has sent"], "ans": 1},
        {"q": "She asked me where I ___.", "opts": ["live", "lived", "living", "am living"], "ans": 1},
        {"q": "I look forward to ___ from you soon.", "opts": ["hear", "hearing", "heard", "be heard"], "ans": 1}
    ],
    "B2": [
        {"q": "Neither John nor his friends ___ coming.", "opts": ["is", "are", "was", "be"], "ans": 1},
        {"q": "I wish I ___ more time to finish the project.", "opts": ["have", "had", "will have", "having"], "ans": 1},
        {"q": "By the time we got there, the movie ___.", "opts": ["started", "had started", "has started", "was starting"], "ans": 1},
        {"q": "She denied ___ the confidential file.", "opts": ["take", "to take", "taking", "taken"], "ans": 2},
        {"q": "Hardly anyone showed up, ___?", "opts": ["didn't they", "did they", "didn't he", "did he"], "ans": 1}
    ],
    "C1": [
        {"q": "Not only ___ late, but he also forgot his notes.", "opts": ["he was", "was he", "he is", "is he"], "ans": 1},
        {"q": "Had I known about the traffic, I ___ earlier.", "opts": ["would leave", "would have left", "left", "had left"], "ans": 1},
        {"q": "It is high time we ___ decisive action.", "opts": ["take", "took", "taken", "will take"], "ans": 1},
        {"q": "Seldom ___ such a breathtaking performance.", "opts": ["I have seen", "have I seen", "I saw", "did I saw"], "ans": 1},
        {"q": "The proposal was rejected ___ its high cost.", "opts": ["on account of", "in spite", "even though", "whereas"], "ans": 0}
    ]
}

FALLBACK_SCRAMBLE = {
    "A1": "I drink coffee every morning",
    "A2": "She went to the park yesterday",
    "B1": "Learning English opens many great opportunities",
    "B2": "Despite the heavy rain they continued their journey",
    "C1": "Hardly had the meeting begun when the lights went out"
}

# ==========================================
# 4. FOYDALANUVCHI, DARAJA VA OVOZ FUNKSIYALARI
# ==========================================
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

def update_streak(sid):
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    last = users_db[sid].get("last_day", "")
    streak = users_db[sid].get("streak", 0)
    if last == today:
        return streak
    elif last == yesterday:
        streak += 1
    else:
        streak = 1
    users_db[sid]["streak"] = streak
    users_db[sid]["last_day"] = today
    return streak

def ensure_user(uid, name="Foydalanuvchi", uname="yo'q"):
    sid = str(uid)
    if sid not in users_db:
        users_db[sid] = {
            "name": name,
            "username": uname,
            "score": 0,
            "level": "A1",
            "streak": 1,
            "last_day": datetime.now().strftime("%Y-%m-%d"),
            "refs": 0,
            "txt": 0,
            "voc": 0
        }
        save_data()
        return True
    if "level" not in users_db[sid]:
        users_db[sid]["level"] = calc_level_by_score(users_db[sid].get("score", 0))
    update_streak(sid)
    return False

def add_points(uid, pts):
    sid = str(uid)
    ensure_user(uid)
    users_db[sid]["score"] += pts
    save_data()

def set_user_level(cid, lvl):
    lvl = lvl.upper().strip()
    if lvl not in ["A1", "A2", "B1", "B2", "C1"]:
        return False
    ensure_user(cid)
    users_db[str(cid)]["level"] = lvl
    save_data()
    return True

def send_tts_voice(cid, text):
    clean = text.strip()[:190]
    if not clean:
        return
    try:
        q = urllib.parse.quote(clean)
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&tl=en&client=tw-ob&q={q}"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=12)
        if r.status_code == 200 and len(r.content) > 500:
            bot.send_voice(cid, ("pronunciation.mp3", r.content), caption=f"🔊 Talaffuz: {clean}")
        else:
            bot.send_message(cid, "⚠️ Ovozli talaffuzni yuklab bo'lmadi, birozdan keyin urinib ko'ring.")
    except Exception:
        bot.send_message(cid, "⚠️ Ovozli talaffuzda xatolik yuz berdi.")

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
    ensure_user(cid)
    m = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    m.add("🏅 Darajam", "🧭 Darajani aniqlash")
    m.add("📚 Kun so'zi", "🎯 Quiz Test")
    m.add("📖 Hikoya o'qish", "🧩 Gap tuzish")
    m.add("🌐 Tarjima qilish", "📝 Matn tekshirish")
    m.add("🗣 AI Suhbatdosh", "📄 IELTS Writing")
    m.add("🎙 Speaking tahlili", "💡 Grammatika")
    m.add("🏆 Top 10 Reyting", "📊 Statistika")
    m.add("🤝 Do'stni taklif qilish", "ℹ️ Yordam")
    if cid == ADMIN_ID:
        m.add("👑 Admin Panel")
    return m

def admin_menu():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    m.add("👥 Obunachilar soni", "📋 Obunachilar ro'yxati")
    m.add("📢 Hammaga xabar yuborish", "🔗 Majburiy obuna")
    m.add("🔙 Asosiy menyu")
    return m

def ask_ai(sys_msg, text, temp=0.65):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_KEY}"}
    for model in ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"]:
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": text}
            ],
            "temperature": temp
        }
        try:
            r = requests.post(url, json=data, headers=headers, timeout=15)
            if r.status_code == 200:
                return r.json()['choices'][0]['message']['content']
        except Exception:
            continue
    return None

# ==========================================
# 5. INTERAKTIV O'YINLAR VA DARAJA TANLASH
# ==========================================
def show_level_selector(cid):
    ensure_user(cid)
    lvl = users_db[str(cid)].get("level", "A1")
    user_states[cid] = "choose_level"
    mk = types.InlineKeyboardMarkup(row_width=3)
    mk.add(
        types.InlineKeyboardButton("🟢 A1 (Beginner)", callback_data="setlvl_A1"),
        types.InlineKeyboardButton("🔵 A2 (Elementary)", callback_data="setlvl_A2"),
        types.InlineKeyboardButton("🟡 B1 (Intermediate)", callback_data="setlvl_B1"),
        types.InlineKeyboardButton("🟠 B2 (Upper-Inter)", callback_data="setlvl_B2"),
        types.InlineKeyboardButton("🔴 C1 (Advanced)", callback_data="setlvl_C1")
    )
    bot.send_message(
        cid,
        f"🏅 Sizning hozirgi darajangiz: {lvl}\n\nQuyidagi tugmalardan birini tanlang yoki darajangizni yozib yuboring (masalan: B1):\n\n"
        "• A1 — Boshlang'ich\n• A2 — Elementar\n• B1 — O'rta\n• B2 — O'rtadan yuqori\n• C1 — Yuqori (Advanced)",
        reply_markup=mk
    )

def send_daily_word(cid):
    lvl = users_db[str(cid)].get("level", "A1")
    raw = ask_ai(
        f"Generate 1 useful English word strictly for CEFR level {lvl}. Return ONLY raw JSON without markdown: "
        '{"word": "English word", "uz": "Uzbek meaning", "ex": "One clear English example sentence"}',
        f"Give one {lvl} word.",
        temp=0.9
    )
    w, m, ex = None, None, None
    if raw:
        try:
            clean = raw.strip()
            if "```" in clean:
                clean = clean.split("```")[1].replace("json", "").strip()
            data = json.loads(clean)
            w, m, ex = data.get("word"), data.get("uz"), data.get("ex")
        except Exception:
            pass
    if not w:
        w, m, ex = random.choice(LEVEL_VOCAB.get(lvl, LEVEL_VOCAB["A1"]))
    user_tts[cid] = f"{w}. {ex}"
    mk = types.InlineKeyboardMarkup()
    mk.add(types.InlineKeyboardButton("🔊 Talaffuzini eshitish", callback_data="tts_play"))
    bot.send_message(cid, f"📚 Kun so'zi [Daraja: {lvl}]:\n\n🔹 {w} — {m}\n📝 Misol: {ex}", reply_markup=mk)

def generate_ai_quiz(cid, lvl):
    asked = user_asked_quizzes.setdefault(cid, [])
    topics = [
        "tenses", "prepositions", "articles", "conditionals", "phrasal verbs",
        "idioms", "word formation", "relative clauses", "modal verbs", "passive voice",
        "gerunds and infinitives", "synonyms", "collocations", "reported speech"
    ]
    topic = random.choice(topics)
    avoid_text = f" Do NOT repeat any of these questions: {asked[-15:]}" if asked else ""
    prompt = (
        f"Generate 1 completely new, creative multiple-choice English question on the topic '{topic}' strictly for CEFR level {lvl}.{avoid_text} "
        "Randomize the position of the correct answer (0, 1, 2, or 3). "
        "Return ONLY valid JSON without markdown fences: "
        '{"q": "question text", "opts": ["opt1", "opt2", "opt3", "opt4"], "ans": 0}'
    )
    raw = ask_ai("You are a creative JSON quiz generator. Always create fresh, non-repetitive questions.", prompt, temp=0.95)
    if raw:
        try:
            clean = raw.strip()
            if "```" in clean:
                clean = clean.split("```")[1].replace("json", "").strip()
            data = json.loads(clean)
            if "q" in data and len(data.get("opts", [])) == 4 and isinstance(data.get("ans"), int):
                if data["q"] not in asked:
                    asked.append(data["q"])
                    if len(asked) > 30:
                        asked.pop(0)
                    return data
        except Exception:
            pass
    pool = [item for item in FALLBACK_QUIZZES.get(lvl, FALLBACK_QUIZZES["A1"]) if item["q"] not in asked]
    if not pool:
        pool = FALLBACK_QUIZZES.get(lvl, FALLBACK_QUIZZES["A1"])
    chosen = random.choice(pool)
    asked.append(chosen["q"])
    return chosen

def send_quiz(cid):
    ensure_user(cid)
    lvl = users_db[str(cid)].get("level", "A1")
    q = generate_ai_quiz(cid, lvl)
    user_quiz[cid] = {"ans": q["ans"], "correct_text": q["opts"][q["ans"]]}
    mk = types.InlineKeyboardMarkup(row_width=2)
    btns = [types.InlineKeyboardButton(opt, callback_data=f"qz_{i}") for i, opt in enumerate(q["opts"])]
    mk.add(*btns)
    bot.send_message(cid, f"🎯 Tezkor Test [Daraja: {lvl}] (+10 ball):\n\n❓ {q['q']}", reply_markup=mk)

def send_story(cid):
    lvl = users_db[str(cid)].get("level", "A1")
    wait = bot.send_message(cid, f"📖 {lvl} darajasiga mos qiziqarli hikoya tayyorlanmoqda...")
    story = ask_ai(
        f"Write a short, engaging English story (5-7 sentences) strictly tailored for CEFR level {lvl}. "
        "Below the story, list 3 key vocabulary words with Uzbek translations, and 1 comprehension question in English for the student to answer.",
        f"Create a {lvl} mini-story.",
        temp=0.85
    ) or "Once upon a time, a young student decided to learn English every day. Soon, he could speak with people from all over the world!\n\n❓ Question: What did the student decide to do every day?"
    add_points(cid, 5)
    user_states[cid] = "story_ans"
    first_sentence = story.split("\n")[0]
    user_tts[cid] = first_sentence if any("a" <= c.lower() <= "z" for c in first_sentence) else "Once upon a time"
    mk = types.InlineKeyboardMarkup()
    mk.add(types.InlineKeyboardButton("🔊 Boshlanishini eshitish", callback_data="tts_play"))
    bot.edit_message_text(f"📖 Mini Hikoya [Daraja: {lvl}] (+5 ball):\n\n{story}\n\n✍️ Savolga ingliz tilida javob yozib yuboring!", cid, wait.message_id, reply_markup=mk)

def send_scramble(cid):
    lvl = users_db[str(cid)].get("level", "A1")
    raw = ask_ai(
        f"Generate 1 natural English sentence (5 to 9 words) strictly for CEFR level {lvl}, with no punctuation at the end. Return ONLY the sentence.",
        f"Give one {lvl} English sentence.",
        temp=0.9
    )
    sentence = raw.strip().rstrip(".!?") if raw and 3 <= len(raw.split()) <= 11 else FALLBACK_SCRAMBLE.get(lvl, "I drink coffee every morning")
    words = sentence.split()
    shuffled = words[:]
    while shuffled == words and len(words) > 1:
        random.shuffle(shuffled)
    user_scramble[cid] = sentence
    user_states[cid] = "scramble"
    bot.send_message(
        cid,
        f"🧩 Gap tuzish o'yini [Daraja: {lvl}] (+15 ball):\n\nQuyidagi aralash so'zlardan to'g'ri inglizcha gap tuzib yozing:\n\n🔀 {' / '.join(shuffled)}"
    )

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
        lvl = "A1" if c <= 1 else ("A2" if c == 2 else ("B1" if c <= 4 else ("B2" if c == 5 else "C1")))
        set_user_level(cid, lvl)
        user_placement[cid] = None
        bot.send_message(
            cid,
            f"🎓 Darajani aniqlash testi yakunlandi!\n\n✅ To'g'ri javoblar: {c} / 6\n🏅 Sizning darajangiz: {lvl} etib belgilandi!",
            reply_markup=get_menu(cid)
        )
        return

    q = PLACEMENT_QUESTIONS[idx]
    mk = types.InlineKeyboardMarkup(row_width=2)
    btns = [types.InlineKeyboardButton(opt, callback_data=f"pl_{i}") for i, opt in enumerate(q["opts"])]
    mk.add(*btns)
    bot.send_message(cid, f"🧭 Darajani aniqlash testi:\n\n❓ {q['q']}", reply_markup=mk)

# ==========================================
# 6. ASOSIY BUYRUQLAR VA TUGMALAR (CALLBACK)
# ==========================================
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
    streak = users_db[str(cid)].get("streak", 1)
    bot.send_message(
        cid,
        f"Salom, {name}! Super AI Ingliz tili ustozingizga xush kelibsiz! 🎓\n\n🏅 Darajangiz: {lvl}  |  🔥 Streak: {streak} kun\n💡 '🏅 Darajam' tugmasi orqali o'z darajangizni o'zgartirishingiz mumkin!",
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

    elif data == "tts_play":
        bot.answer_callback_query(call.id, "🔊 Ovoz tayyorlanmoqda...")
        phrase = user_tts.get(cid)
        if phrase:
            send_tts_voice(cid, phrase)
        else:
            bot.send_message(cid, "Avval '📚 Kun so'zi' yoki '🌐 Tarjima qilish' dan foydalaning.")

    elif data.startswith("setlvl_"):
        lvl = data.split("_")[1]
        set_user_level(cid, lvl)
        user_states[cid] = "general"
        bot.answer_callback_query(call.id, f"Darajangiz {lvl} ga o'zgartirildi!")
        bot.edit_message_text(
            f"✅ Ajoyib! Sizning darajangiz {lvl} etib belgilandi!\n\nEndi barcha bo'limlar {lvl} darajasida ishlaydi!",
            cid,
            call.message.message_id
        )
        bot.send_message(cid, "Asosiy menyu:", reply_markup=get_menu(cid))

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

# ==========================================
# 7. OVOZLI VA MEDIA XABARLAR
# ==========================================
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

# ==========================================
# 8. MATNLI XABARLAR VA MENYU HANDLER
# ==========================================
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
                bot.send_message(cid, f"✅ Majburiy kanal {ch} etib belgilandi!", reply_markup=admin_menu())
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

    if t in ["🏅 Darajam", "🏅 Darajamni ko'rish"]:
        show_level_selector(cid)
        return
    elif "Darajani aniqlash" in t:
        start_placement(cid)
        return
    elif "Hikoya o'qish" in t:
        send_story(cid)
        return
    elif "Gap tuzish" in t:
        send_scramble(cid)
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
        lvl = users_db[str(cid)].get("level", "A1")
        user_states[cid] = "chat"
        bot.send_message(cid, f"🗣 AI Suhbatdosh yoqildi [Daraja: {lvl}]!\nHello! Let's practice English at {lvl} level. How was your day?")
        return
    elif "IELTS Writing" in t:
        user_states[cid] = "ielts"
        bot.send_message(cid, "📄 IELTS Writing rejimi yoqildi!\nInshoingizni (Essay) yuboring:")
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
        send_daily_word(cid)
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
        bot.send_message(
            cid,
            f"📊 Sizning natijalaringiz:\n\n🏅 Darajangiz: {u.get('level', 'A1')}\n🔥 Kunlik Streak: {u.get('streak', 1)} kun\n⭐ Umumiy ball: {u.get('score', 0)}"
        )
        return
    elif "Yordam" in t:
        bot.send_message(cid, "ℹ️ '🏅 Darajam' tugmasi orqali o'z darajangizni (A1–C1) ko'rishingiz va o'zgartirishingiz mumkin.")
        return

    st = user_states.get(cid, "general")
    lvl = users_db[str(cid)].get("level", "A1")

    if st == "choose_level" or t.upper() in ["A1", "A2", "B1", "B2", "C1"]:
        if set_user_level(cid, t):
            user_states[cid] = "general"
            bot.send_message(cid, f"✅ Ajoyib! Darajangiz {t.upper()} etib belgilandi!", reply_markup=get_menu(cid))
            return
        else:
            bot.send_message(cid, "Iltimos, A1, A2, B1, B2 yoki C1 dan birini tanlang.")
            return

    if st == "scramble":
        target = user_scramble.get(cid, "")
        clean_user = t.lower().rstrip(".!?").strip()
        clean_target = target.lower().rstrip(".!?").strip()
        if clean_user == clean_target:
            add_points(cid, 15)
            user_tts[cid] = target
            mk = types.InlineKeyboardMarkup()
            mk.add(types.InlineKeyboardButton("🔊 Talaffuzini eshitish", callback_data="tts_play"))
            bot.send_message(cid, f"🎉 Barakalla! To'g'ri (+15 ball):\n✅ {target}", reply_markup=mk)
        else:
            bot.send_message(cid, f"❌ Xato! To'g'ri gap: {target}")
        user_states[cid] = "general"
        return

    users_db[str(cid)]["txt"] += 1
    add_points(cid, 2)
    wait = bot.reply_to(msg, "🤔 O'ylanmoqda...")

    if st == "tr":
        ans = ask_ai("Translate the text between English and Uzbek. Output ONLY translated text.", t) or "Xatolik."
        english_part = ans
        if any(c in "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ" for c in ans):
            for line in ans.split("\n"):
                if any("a" <= ch.lower() <= "z" for ch in line):
                    english_part = line
                    break
        user_tts[cid] = english_part if any("a" <= c.lower() <= "z" for c in english_part) else t
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton("🔊 Talaffuzini eshitish", callback_data="tts_play"))
        bot.edit_message_text(f"🌐 Tarjima:\n\n{ans}", cid, wait.message_id, reply_markup=mk)
        return
    elif st == "story_ans":
        user_states[cid] = "general"
        header = "📖 Hikoya javob tahlili:\n\n"
        p = "Evaluate the student's answer gently in Uzbek."
    elif st == "chk":
        header = "📝 Matn tahlili:\n\n"
        p = "Check English grammar errors and explain in Uzbek."
    elif st == "chat":
        header = f"🗣 AI Suhbatdosh [{lvl}]:\n\n"
        p = f"Chat with a {lvl} student in English (2-3 sentences). Give tips in Uzbek if needed."
    elif st == "ielts":
        header = "📄 IELTS Writing Tahlili:\n\n"
        p = "Evaluate essay, give Band Score and feedback in Uzbek."
    else:
        header = "🎓 AI Ustoz:\n\n"
        p = f"Answer clearly in Uzbek for a {lvl} student."

    ans = ask_ai(p, t) or "Xatolik yuz berdi."
    bot.edit_message_text(f"{header}{ans}", cid, wait.message_id)

if __name__ == "__main__":
    try:
        bot.remove_webhook()
    except Exception:
        pass
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
