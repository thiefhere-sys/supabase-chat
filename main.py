import asyncio
import os
import aiohttp
from aiohttp import web

# --- Web Server (For Railway / Render Health Checks) ---
async def handle(request):
    return web.Response(text="Bot Alive")


async def run_server():
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"🌐 Web server running on port {port}", flush=True)
    return runner


# --- Telegram Meme Sender ---
async def fetch_and_send_meme(session: aiohttp.ClientSession, bot_token: str, chat_id: str):
    try:
        async with session.get("https://meme-api.com/gimme", timeout=15) as response:
            if response.status != 200:
                print(f"⚠️ Failed to fetch meme from API (Status: {response.status})", flush=True)
                return

            data = await response.json()

            if data.get("nsfw"):
                print("⚠️ NSFW meme skipped.", flush=True)
                return

            image_url = data.get("url")
            title = data.get("title") or "Fresh Meme"
            subreddit = data.get("subreddit")

            if not image_url:
                print("⚠️ Meme image URL not found.", flush=True)
                return

            caption = f"🔥 <b>{title}</b>"
            if subreddit:
                caption += f"\n📌 r/{subreddit}"

            send_photo_url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
            payload = {
                "chat_id": chat_id,
                "photo": image_url,
                "caption": caption,
                "parse_mode": "HTML",
            }

            async with session.post(send_photo_url, data=payload, timeout=20) as tg_res:
                if tg_res.status == 200:
                    print("✅ Auto meme posted to Telegram successfully!", flush=True)
                else:
                    err_text = await tg_res.text()
                    print(f"❌ Telegram upload failed ({tg_res.status}): {err_text}", flush=True)

    except Exception as e:
        print(f"❌ Error in fetch_and_send_meme: {e}", flush=True)


# --- Auto Meme Loop (Har 3 ghante mein) ---
# Agar minutes mein karna ho toh interval_seconds = 30 * 60 kar dein
async def auto_meme_loop(bot_token: str, chat_id: str, interval_seconds: int = 3 * 60 * 60):
    print("🤖 TELEGRAM MEME BOT IS ONLINE!", flush=True)
    async with aiohttp.ClientSession() as session:
        while True:
            await fetch_and_send_meme(session, bot_token, chat_id)
            await asyncio.sleep(interval_seconds)


async def main():
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        print("❌ TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is missing!", flush=True)
        return

    runner = None
    try:
        runner = await run_server()
        await auto_meme_loop(bot_token, chat_id, interval_seconds=3 * 60 * 60)
    except Exception as e:
        print(f"❌ Error occurred: {e}", flush=True)
    finally:
        if runner:
            await runner.cleanup()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
