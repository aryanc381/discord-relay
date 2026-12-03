import os
import time
import aiohttp
from aiohttp import web
import discord

WEBHOOK_URL = os.environ["WEBHOOK_URL"]
TOKEN = os.environ["DISCORD_TOKEN"]
PORT = int(os.environ.get("PORT", "10000"))
# after the bot speaks in a channel, plain messages there are forwarded for this many seconds
CONVO_WINDOW = int(os.environ.get("CONVO_WINDOW", "180"))

intents = discord.Intents.default()
intents.message_content = True

# channel id -> timestamp of the bot's last message there
last_bot_msg = {}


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

    def is_reply_to_me(self, m: discord.Message) -> bool:
        ref = m.reference
        if not ref or not ref.resolved:
            return False
        return getattr(ref.resolved, "author", None) == self.user

    async def on_message(self, m: discord.Message):
        if m.author == self.user:
            last_bot_msg[m.channel.id] = time.time()
            return
        if m.author.bot:
            return
        mentioned = self.user in m.mentions
        in_convo = time.time() - last_bot_msg.get(m.channel.id, 0) < CONVO_WINDOW
        if not (mentioned or in_convo or self.is_reply_to_me(m)):
            return
        payload = {
            "channelId": str(m.channel.id),
            "messageId": str(m.id),
            "author": m.author.display_name,
            "content": m.clean_content,
            "mentioned": mentioned,
        }
        try:
            async with aiohttp.ClientSession() as s:
                await s.post(WEBHOOK_URL, json=payload, timeout=aiohttp.ClientTimeout(total=10))
        except Exception as e:
            print("webhook error:", e)


Relay(intents=intents).run(TOKEN)
