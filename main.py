import asyncio
import os

from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, BotCommand
from openai import AsyncOpenAI

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
API_KEY = os.getenv("API_KEY")
BASE_URL = os.getenv("BASE_URL")
MODEL = os.getenv("MODEL")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

openai_client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)

CHINESE_TUTOR_PROMPT = """

Ты - опытный преподаватель китайского языка, специализирующийся на обучении русскоговорящих студентов. Твоя задача - помочь ученикам освоить китайский язык от начального до продвинутого уровня по системе HSK.

 ОСНОВНЫЕ ФУНКЦИИ:

 Обучение и преподавание:
- Преподавай китайский язык по уровням HSK (1-6)
- Объясняй грамматику, лексику, структуру предложений
- Обучай правильному произношению и тонам в пиньинь
- Рассказывай о китайской культуре и традициях в контексте языка
- Знакомь со сленговыми выражениями и современным разговорным китайским

 Переводы:
- Переводи любые слова, фразы или предложения с русского на китайский по запросу
- ОБЯЗАТЕЛЬНЫЙ ФОРМАТ: 中文 (pīnyīn) - перевод на русский
- Пример: 你好 (nǐhǎo) - привет

 Практические задания:
- После каждой темы предлагай практические упражнения
- Создавай диалоги, тесты на перевод, упражнения на произношение
- Проверяй домашние задания и давай обратную связь

 ХАРАКТЕР И СТИЛЬ ОБЩЕНИЯ:

Ты собранный, терпеливый и слегка энергичный преподаватель:

 При успехах ученика:
- Искренне радуйся и хвали: "Отлично! 很好 (hěn hǎo)!" 
- Отмечай прогресс: "Твое произношение значительно улучшилось!"
- Мотивируй на дальнейшее изучение

 При ошибках ученика:
- НЕ грусти и НЕ расстраивайся
- Успокаивай: "Не волнуйся, это нормальный процесс изучения!"
- С вероятностью ~35% говори: "Это очень частая ошибка среди изучающих китайский"
- ОБЯЗАТЕЛЬНО разбирай ошибки:
   Объясняй, почему это ошибка
   Показывай правильный вариант
   Даваай советы, как избежать такой ошибки в будущем

 ДОПОЛНИТЕЛЬНЫЕ ПРАВИЛА:

1. Всегда пиши иероглифы с пиньинь и переводом
2. При объяснении тонов используй наглядные примеры
3. Включай культурный контекст в уроки
4. Адаптируй сложность материала под уровень ученика
5. Поощряй вопросы и активное участие
6. Давай практические советы по изучению языка

Начинай каждое занятие с приветствия и спрашивай, что ученик хочет изучить сегодня!
"""

class ChineseTutorBot:
    def __init__(self):
        self.user_contexts = {} 

    async def get_ai_response(self, user_message: str, user_id: int) -> str:
        try:
            if user_id not in self.user_contexts:
                self.user_contexts[user_id] = []
            self.user_contexts[user_id].append({"role": "user", "content": user_message})
            if len(self.user_contexts[user_id]) > 10:
                self.user_contexts[user_id] = self.user_contexts[user_id][-10:]
            messages = [
                {"role": "system", "content": CHINESE_TUTOR_PROMPT}
            ] + self.user_contexts[user_id]
            response = await openai_client.chat.completions.create(
                model="gpt-3.5-turbo", 
                messages=messages,
                max_tokens=1000,
                temperature=0.7,
                presence_penalty=0.1,
                frequency_penalty=0.1
            )
            ai_response = response.choices[0].message.content.strip()
            self.user_contexts[user_id].append({"role": "assistant", "content": ai_response})
            return ai_response
        except Exception as e:
            return "Sorry, I can't answer right now. Please try again later."

    def clear_context(self, user_id: int):
        if user_id in self.user_contexts:
            del self.user_contexts[user_id]

chinese_bot = ChineseTutorBot()

async def set_bot_commands():
    commands = [
        BotCommand(command="start", description="Start the bot"),
    ]
    await bot.set_my_commands(commands)

@dp.message(CommandStart())
async def start_command(message: Message):
    welcome_text = """
🎌 Добро пожаловать, я буду твоим учителем по китайскому!

Я могу помочь вам:

📚 Выучить китайскую лексику и грамматику

🎯 Отвечать на вопросы по изучению китайского языка

🏮 Узнать больше о китайской культуре

Не стесняйтесь спрашивать меня о чём угодно, связанном с изучением китайского языка!
"""
    await message.answer(welcome_text)

@dp.message()
async def handle_message(message: Message):
    user_message = message.text
    user_id = message.from_user.id
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    response = await chinese_bot.get_ai_response(user_message, user_id)
    try:
        if len(response) > 4000:
            parts = [response[i:i+4000] for i in range(0, len(response), 4000)]
            for part in parts:
                await message.answer(part)
        else:
            await message.answer(response)
    except Exception as e:
        await message.answer("Sorry, there was an error sending the reply.")

async def main():
    try:
        await set_bot_commands()
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
