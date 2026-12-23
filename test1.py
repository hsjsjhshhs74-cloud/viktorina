import asyncio
import os
import random
import sqlite3
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()



dp = Dispatcher()

QUESTIONS = [
    {"q": "Какая планета самая большая в Солнечной системе?", "options": ["Земля", "Марс", "Юпитер", "Сатурн"], "ans": "Юпитер"},
    {"q": "Сколько континентов на Земле?", "options": ["5", "6", "7", "8"], "ans": "6"},
    {"q": "Какой язык программирования мы сейчас используем?", "options": ["Java", "C++", "Python", "PHP"], "ans": "Python"},
    {"q": "Столица Франции?", "options": ["Берлин", "Мадрид", "Рим", "Париж"], "ans": "Париж"},
    {"q": "Сколько байт в одном килобайте (по стандарту)?", "options": ["100", "512", "1000", "1024"], "ans": "1024"},
    {"q": "Какой газ преобладает в атмосфере Земли?", "options": ["Кислород", "Азот", "Углекислый газ", "Водород"], "ans": "Азот"},
    {"q": "В каком году человек впервые полетел в космос?", "options": ["1957", "1961", "1969", "1975"], "ans": "1961"},
    {"q": "Самое глубокое озеро в мире?", "options": ["Виктория", "Байкал", "Иссык-Куль", "Танганьика"], "ans": "Байкал"},
    {"q": "Сколько цветов у радуги?", "options": ["5", "6", "7", "8"], "ans": "7"},
    {"q": "Какое животное самое быстрое на суше?", "options": ["Лев", "Гепард", "Антилопа", "Лошадь"], "ans": "Гепард"},
    {"q": "Сколько минут в двух часах?", "options": ["60", "90", "120", "180"], "ans": "120"},
]

def init_db():
    conn = sqlite3.connect("quiz.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            best_score INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def save_result(user_id: int, username: str, score: int):
    conn = sqlite3.connect("quiz.db")
    cur = conn.cursor()
    cur.execute("SELECT best_score FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    
    if row is None:
        cur.execute("INSERT INTO users (user_id, username, best_score) VALUES (?, ?, ?)", (user_id, username, score))
    else:
        new_best = max(row[0], score)
        cur.execute("UPDATE users SET best_score = ?, username = ? WHERE user_id = ?", (new_best, username, user_id))
        
    conn.commit()
    conn.close()

def get_result(user_id: int):
    conn = sqlite3.connect("quiz.db")
    cur = conn.cursor()
    cur.execute("SELECT best_score FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

class QuizState(StatesGroup):
    answering = State()


def main_menu_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Начать игру")],
            [KeyboardButton(text="Мой результат"), KeyboardButton(text="Помощь")]
        ],
        resize_keyboard=True
    )

def options_kb(options: list):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=options[0]), KeyboardButton(text=options[1])],
            [KeyboardButton(text=options[2]), KeyboardButton(text=options[3])]
        ],
        resize_keyboard=True
    )

@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\nДобро пожаловать в бота «Викторина».\nВыбери действие в меню:",
        reply_markup=main_menu_kb()
    )

@dp.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("Сейчас нет активной игры.", reply_markup=main_menu_kb())
        return
    await state.clear()
    await message.answer("Игра остановлена. Возвращаемся в главное меню.", reply_markup=main_menu_kb())

@dp.message(F.text == "Помощь")
async def cmd_help(message: Message):
    await message.answer(
        "📌 **Правила игры:**\n"
        "1. Нажми «Начать игру».\n"
        "2. Ответь на 10 случайных вопросов.\n"
        "3. За каждый правильный ответ даётся 1 балл.\n"
        "4. Чтобы прервать игру в любой момент, напиши /cancel."
    )

@dp.message(F.text == "Мой результат")
async def cmd_my_result(message: Message):
    score = get_result(message.from_user.id)
    if score is None:
        await message.answer("Ты ещё ни разу не играл! Нажми «Начать игру».")
    else:
        await message.answer(f"🏆 Твой лучший результат: **{score} из 10** баллов.")

@dp.message(F.text.in_({"Начать игру", "Сыграть заново"}))
async def start_quiz(message: Message, state: FSMContext):
    selected_questions = random.sample(QUESTIONS, 10)
    await state.update_data(questions=selected_questions, index=0, score=0)
    await state.set_state(QuizState.answering)
    
    first_q = selected_questions[0]
    await message.answer(
        f"Вопрос 1/10:\n\n{first_q['q']}",
        reply_markup=options_kb(first_q["options"])
    )

@dp.message(QuizState.answering)
async def handle_answer(message: Message, state: FSMContext):
    data = await state.get_data()
    questions = data["questions"]
    index = data["index"]
    score = data["score"]
    
    current_q = questions[index]

    if message.text not in current_q["options"]:
        await message.answer("Пожалуйста, выбери один из вариантов на кнопках или нажми /cancel для выхода.")
        return

    if message.text == current_q["ans"]:
        score += 1
        await message.answer("✅ Правильно! +1 балл.")
    else:
        await message.answer(f"❌ Неправильно. Правильный ответ: {current_q['ans']}")

    index += 1

    if index < len(questions):
        await state.update_data(index=index, score=score)
        next_q = questions[index]
        await message.answer(
            f"Вопрос {index + 1}/10:\n\n{next_q['q']}",
            reply_markup=options_kb(next_q["options"])
        )
    else:
        save_result(message.from_user.id, message.from_user.username or "NoName", score)
        await state.clear()
        
        restart_kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Сыграть заново")],
                [KeyboardButton(text="Мой результат"), KeyboardButton(text="Помощь")]
            ],
            resize_keyboard=True
        )
        await message.answer(
            f"🎉 **Игра окончена!**\nПравильных ответов: {score} из 10.\nТвой счёт: {score} баллов.",
            reply_markup=restart_kb
        )

async def main():
    init_db()
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
