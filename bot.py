import os, re, random, threading, telebot
from flask import Flask
from telebot import types

TOKEN = "9082620788:AAEYwKeD4ww0Nvhbuey6IRVuVbl2pTcohSk"
VAQT_SONIYA = 15

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot 24/7 ishlayapti!"

with open("testlar 1000.txt", "r", encoding="utf-8") as f:
    text = f.read()

parts = text.split("JAVOBLAR KALITI")
keys = dict(re.findall(r"(\d+)\s*-\s*([A-D])", parts[1]))
pattern = re.compile(r"(\d+)\.\s*(.*?)\nA\)\s*(.*?)\nB\)\s*(.*?)\nC\)\s*(.*?)\nD\)\s*(.*?)(?=\n\d+\.|\nIzoh:|$)", re.S)

all_tests = []
for num, q, a, b, c, d in pattern.findall(parts[0]):
    correct_letter = keys.get(num, "A")
    letter_to_idx = {"A": 0, "B": 1, "C": 2, "D": 3}
    all_tests.append({
        "num": int(num),
        "q": f"{num}. " + " ".join(q.split())[:240],
        "opts": [a.strip()[:95], b.strip()[:95], c.strip()[:95], d.strip()[:95]],
        "ans": letter_to_idx.get(correct_letter, 0)
    })

user_sessions = {}

@bot.message_handler(commands=['start'])
def start(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🎲 Tasodifiy 25 ta test", "📚 Bo'limlar (100 tadan)")
    bot.send_message(
        message.chat.id,
        f"Assalomu alaykum! Bazada jami {len(all_tests)} ta test bor.\n⏱ Har bir savolga {VAQT_SONIYA} soniya vaqt beriladi.",
        reply_markup=markup
    )

@bot.message_handler(func=lambda m: m.text == "🎲 Tasodifiy 25 ta test")
def random_quiz(message):
    selected = random.sample(all_tests, min(25, len(all_tests)))
    user_sessions[message.chat.id] = {"tests": selected, "idx": 0, "score": 0, "timer": None}
    send_next_poll(message.chat.id)

@bot.message_handler(func=lambda m: m.text == "📚 Bo'limlar (100 tadan)")
def sections(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [types.InlineKeyboardButton(f"{i*100+1}-{(i+1)*100}", callback_data=f"sec_{i}") for i in range(10)]
    markup.add(*buttons)
    bot.send_message(message.chat.id, "Qaysi 100 talik bo'limni ishlaysiz?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("sec_"))
def start_section(call):
    sec = int(call.data.split("_")[1])
    selected = all_tests[sec*100 : (sec+1)*100]
    user_sessions[call.message.chat.id] = {"tests": selected, "idx": 0, "score": 0, "timer": None}
    bot.answer_callback_query(call.id)
    send_next_poll(call.message.chat.id)

def on_timeout(chat_id, expected_idx):
    session = user_sessions.get(chat_id)
    if session and session["idx"] == expected_idx:
        bot.send_message(chat_id, "⏰ Vaqt tugadi! Keyingi savol:")
        session["idx"] += 1
        send_next_poll(chat_id)

def send_next_poll(chat_id):
    session = user_sessions.get(chat_id)
    if not session:
        return
    if session.get("timer"):
        session["timer"].cancel()

    idx = session["idx"]
    if idx >= len(session["tests"]):
        total = len(session["tests"])
        score = session["score"]
        bot.send_message(chat_id, f"🏁 Test tugadi!\n✅ To'g'ri javoblar: {score} / {total}")
        return

    item = session["tests"][idx]
    msg = bot.send_poll(
        chat_id=chat_id,
        question=f"[{idx+1}/{len(session['tests'])}] {item['q']}"[:255],
        options=item["opts"],
        type="quiz",
        correct_option_id=item["ans"],
        open_period=VAQT_SONIYA,
        is_anonymous=False
    )
    session["poll_id"] = msg.poll.id
    session["correct"] = item["ans"]

    t = threading.Timer(VAQT_SONIYA + 1, on_timeout, args=[chat_id, idx])
    t.start()
    session["timer"] = t

@bot.poll_answer_handler()
def handle_poll_answer(poll_answer):
    chat_id = poll_answer.user.id
    session = user_sessions.get(chat_id)
    if session and poll_answer.poll_id == session.get("poll_id"):
        if session.get("timer"):
            session["timer"].cancel()
        if poll_answer.option_ids and poll_answer.option_ids[0] == session["correct"]:
            session["score"] += 1
        session["idx"] += 1
        send_next_poll(chat_id)

def run_bot():
    bot.infinity_polling()

if __name__ == "__main__":
    threading.Thread(target=run_bot).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
