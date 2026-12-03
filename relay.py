import os
import aiohttp
from aiohttp import web
import discord

WEBHOOK_URL = os.environ["WEBHOOK_URL"]
TOKEN = os.environ["DISCORD_TOKEN"]
PORT = int(os.environ.get("PORT", "10000"))

intents = discord.Intents.default()
intents.message_content = True


class Relay(discord.Client):
    async def setup_hook(self):
        # tiny web server so Render sees a web service and a pinger can keep it awake
        app = web.Application()

        async def health(_):
            return web.Response(text="ok")

        app.add_routes([web.get("/", health), web.get("/health", health)])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", PORT).start()

    async def on_ready(self):
        print(f"Logged in as {self.user}")

    async def on_message(self, m: discord.Message):
        if m.author.bot or self.user not in m.mentions:
            return
        payload = {
            "channelId": str(m.channel.id),
            "messageId": str(m.id),
            "author": m.author.display_name,
            "content": m.clean_content,
        }
        try:
            async with aiohttp.ClientSession() as s:
                await s.post(WEBHOOK_URL, json=payload, timeout=aiohttp.ClientTimeout(total=10))
        except Exception as e:
            print("webhook error:", e)


Relay(intents=intents).run(TOKEN)
