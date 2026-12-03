# discord-relay

A small Discord bot that lets you **call an AI coworker by tagging the bot in Discord**.

Discord can't start an AI agent by itself. This relay stays connected to Discord, watches for messages that mention the bot, and forwards each one to a webhook. The webhook starts the agent, which reads the message and replies in the same channel.

## How it works

```
You tag the bot in Discord
        |
        v
 discord-relay (this repo, hosted on Render)
        |  POST  { channelId, messageId, author, content }
        v
 Webhook trigger  -->  AI coworker runs
        |
        v
 Reply posted in the same channel, as a reply to your message
```

1. The bot connects to Discord with your bot token.
2. When someone (not a bot) mentions it, the relay builds a JSON payload.
3. The relay POSTs the payload to `WEBHOOK_URL`.
4. The agent answers in the channel through its own Discord connection.

### Webhook payload

| Field       | Description                                  |
|-------------|----------------------------------------------|
| `channelId` | Channel where the bot was tagged             |
| `messageId` | The message to reply to                      |
| `author`    | Display name of the sender                   |
| `content`   | Message text, with mentions cleaned up       |

The agent only sees what is in this payload. It has no chat history around the message.

## Files

| File               | Purpose                                                        |
|--------------------|----------------------------------------------------------------|
| `relay.py`         | The bot, plus a tiny web server with `/` and `/health`          |
| `requirements.txt` | Python dependencies (`discord.py`, `aiohttp`)                   |
| `render.yaml`      | Render Blueprint for a free web service                         |

## Setup

### 1. Discord bot
- Create an application at https://discord.com/developers/applications.
- In the **Bot** tab, turn on **Message Content Intent** and copy the bot token.
- Invite the bot to your server with the `bot` scope and the permissions you need (View Channels, Send Messages, Read Message History).

### 2. Environment variables

| Variable        | Where to get it                                              |
|-----------------|--------------------------------------------------------------|
| `DISCORD_TOKEN` | Developer Portal, **Bot** tab, **Reset Token**               |
| `WEBHOOK_URL`   | The webhook trigger URL of your agent                        |

Keep both private. Anyone with the token controls your bot, and anyone with the webhook URL can start your agent.

### 3. Deploy on Render
1. On https://render.com, choose **New, Blueprint** and connect this repo.
2. Pick the **Free** plan and enter the two environment variables when asked.
3. Deploy. The logs should show `Logged in as <your bot>`.

### 4. Keep it awake
Render's free web services sleep after about 15 minutes without traffic, and a sleeping relay misses messages. Add a free monitor (for example UptimeRobot) that requests `https://<your-service>.onrender.com/health` every 5 minutes. Free plan limits change, so check Render's current terms.

## Run locally

```bash
pip install -r requirements.txt
export DISCORD_TOKEN=your-bot-token
export WEBHOOK_URL=https://your-webhook-url
python relay.py
```

## Limitations
- Only messages that tag the bot are forwarded. Messages from other bots are ignored.
- Each message is handled on its own, with no conversation memory.
- On a sleeping free host, messages sent while it is asleep are lost.
