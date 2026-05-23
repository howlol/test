import logging
import sys
import random
import re
from collections import defaultdict
from aiogram import Bot, Dispatcher, types, F
import asyncio

# --- КОНФИГУРАЦИЯ ---
API_TOKEN = 'ТВОЙ_ТОКЕН_СГЛЫПЫ'  # создай нового бота через @BotFather
GROUP_CHAT_ID = -100XXXXXXXXXX    # тот же ID группы что и у Кими

REPLY_CHANCE = 0.4      # вероятность ответить на сообщение (40%)
MIN_WORDS = 3           # минимум слов для обучения
MARKOV_ORDER = 2        # порядок цепи (чем выше — тем связнее текст)
MIN_CORPUS = 20         # минимум фраз в базе до начала генерации

# --- ЛОГГИРОВАНИЕ ---
logger = logging.getLogger()
logger.setLevel(logging.INFO)
if logger.handlers:
    logger.handlers.clear()
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(handler)

# --- МАРКОВСКАЯ ЦЕПЬ ---
class MarkovChain:
    def __init__(self, order=2):
        self.order = order
        self.model = defaultdict(list)
        self.corpus = []

    def train(self, text: str):
        text = text.strip()
        if not text or len(text.split()) < MIN_WORDS:
            return
        self.corpus.append(text)
        words = text.split()
        for i in range(len(words) - self.order):
            key = tuple(words[i:i + self.order])
            self.model[key].append(words[i + self.order])

    def generate(self, max_words=20) -> str | None:
        if len(self.corpus) < MIN_CORPUS or not self.model:
            return None

        # Стартуем с рандомного ключа
        key = random.choice(list(self.model.keys()))
        result = list(key)

        for _ in range(max_words):
            if key not in self.model:
                break
            next_word = random.choice(self.model[key])
            result.append(next_word)
            key = tuple(result[-self.order:])

        return ' '.join(result)

    @property
    def ready(self) -> bool:
        return len(self.corpus) >= MIN_CORPUS


markov = MarkovChain(order=MARKOV_ORDER)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()


def clean_text(text: str) -> str:
    # Убираем команды, ссылки, упоминания
    text = re.sub(r'/\w+(@\w+)?', '', text)
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'@\w+', '', text)
    return text.strip()


# Обучаемся на всех сообщениях людей в группе
@dp.message(F.chat.id == GROUP_CHAT_ID, ~F.from_user.is_bot)
async def learn_and_maybe_reply(message: types.Message):
    text = message.text or ""
    cleaned = clean_text(text)

    if cleaned:
        markov.train(cleaned)
        logger.info(f"[LEARN] Обучился на: {cleaned[:60]} | База: {len(markov.corpus)} фраз")

    # Иногда отвечаем
    if markov.ready and random.random() < REPLY_CHANCE:
        generated = markov.generate()
        if generated:
            await asyncio.sleep(random.uniform(1, 3))  # имитация набора
            await message.reply(generated)
            logger.info(f"[GEN] Сгенерировал: {generated}")


# Отвечаем на сообщения от ботов (Bot-to-Bot)
@dp.message(F.chat.id == GROUP_CHAT_ID, F.from_user.is_bot)
async def reply_to_bot(message: types.Message):
    text = message.text or ""
    logger.info(f"[BOT-TO-BOT] Сообщение от бота @{message.from_user.username}: {text[:60]}")

    if not markov.ready:
        logger.info(f"[BOT-TO-BOT] База ещё мала ({len(markov.corpus)} фраз), молчим")
        return

    # На ботов отвечаем чаще
    if random.random() < 0.8:
        generated = markov.generate()
        if generated:
            await asyncio.sleep(random.uniform(1, 3))
            await message.reply(generated)
            logger.info(f"[GEN] Ответил боту: {generated}")


async def main():
    print("=== СГЛЫПА ЗАПУСКАЕТСЯ ===", flush=True)
    me = await bot.get_me()
    logger.info(f"[BOT] Онлайн: @{me.username}")
    logger.info(f"[BOT] Группа: {GROUP_CHAT_ID}")
    logger.info(f"[BOT] Шанс ответа людям: {REPLY_CHANCE*100}%")

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
