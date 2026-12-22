from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from voprosy import QUESTIONS

router = Router()

class QuizState(StatesGroup):
    in_progress = State()


def get_options_keyboard(question_index: int) -> InlineKeyboardMarkup:
    question = QUESTIONS[question_index]
    buttons = []
    
    for idx, option_text in enumerate(question["options"]):
        buttons.append([InlineKeyboardButton(text=option_text, callback_data=f"ans_{idx}")])
        
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def start_quiz(message: Message, state: FSMContext):
    await state.set_state(QuizState.in_progress)
    await state.update_data(current_q=0, score=0)
    
    await message.answer(
        text=QUESTIONS[0]["text"],
        reply_markup=get_options_keyboard(0)
    )


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await message.answer("Привет! Я проведу небольшой тест по Python из 10 вопросов.\nДля отмены в любой момент напиши /cancel.")
    await start_quiz(message, state)


@router.message(Command("cancel"), QuizState.in_progress)
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    
    restart_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Начать заново", callback_data="restart_quiz")]
    ])
    await message.answer("Тест прерван. Чтобы пройти его снова, нажми кнопку ниже:", reply_markup=restart_kb)


@router.callback_query(F.data == "restart_quiz")
async def process_restart(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await start_quiz(callback.message, state)



@router.callback_query(QuizState.in_progress, F.data.startswith("ans_"))
async def process_answer(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    current_q = data["current_q"]
    score = data["score"]
    

    selected_option = int(callback.data.split("_")[1])
    correct_option = QUESTIONS[current_q]["correct"]
    

    if selected_option == correct_option:
        score += 1
        result_text = "✅ Верно!"
    else:
        right_answer_text = QUESTIONS[current_q]["options"][correct_option]
        result_text = f"❌ Неверно. Правильный ответ: {right_answer_text}"
        

    await callback.message.edit_text(
        text=f"{QUESTIONS[current_q]['text']}\n\n{result_text}",
        reply_markup=None
    )
    await callback.answer()
    
    next_q = current_q + 1

    if next_q < len(QUESTIONS):
        await state.update_data(current_q=next_q, score=score)
        await callback.message.answer(
            text=QUESTIONS[next_q]["text"],
            reply_markup=get_options_keyboard(next_q)
        )
    else:
        await state.clear()
        restart_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Начать заново", callback_data="restart_quiz")]
        ])
        await callback.message.answer(
            text=f"Тест завершён!\nПравильных ответов: {score} из {len(QUESTIONS)}",
            reply_markup=restart_kb
        )
