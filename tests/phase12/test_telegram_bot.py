from __future__ import annotations

from app.notifications.telegram.bot import FakeTelegramBotClient


async def test_fake_telegram_bot_sends_text_and_photo() -> None:
    bot = FakeTelegramBotClient()
    text_result = await bot.send_text(chat_id="1", text="hello")
    photo_result = await bot.send_photo(chat_id="1", caption="chart", image_bytes=b"<svg/>")

    assert text_result.sent is True
    assert photo_result.sent is True
    assert [item["type"] for item in bot.sent_messages] == ["text", "photo"]
