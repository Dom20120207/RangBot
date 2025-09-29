import discord
import os
from discord.ext import tasks, commands
from datetime import datetime, timezone, timedelta


# --- Beállítások ---
TOKEN = "IDE_JÖN_A_TOKENED"  # cseréld le a saját bot tokenedre
CHECK_INTERVAL_SECONDS = 5  # 5 mp
INACTIVE_THRESHOLD_HOURS = 48 # 48 óra

# --- Guild és rang ID-k ---
GUILDS = [
    1413798918570901587,  # első guild ID
]

ACTIVE_ROLE_ID = 1421211369872556142   # Aktív rang ID
INACTIVE_ROLE_ID = 1421572415695356125 # Inaktív rang ID

# --- Intents ---
intents = discord.Intents.default()
intents.members = True
intents.messages = True
intents.guilds = True
intents.message_content = False  # Ha később üzenettartalom kell, állítsd True-ra

bot = commands.Bot(command_prefix='!', intents=intents)

# --- Utolsó aktivitás tárolása ---
last_seen = {}  # {guild_id: {user_id: datetime}}

# --- Események ---
@bot.event
async def on_ready():
    print(f"Bejelentkezve: {bot.user}")
    scanner_task.start()

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return

    guild_dict = last_seen.setdefault(message.guild.id, {})
    guild_dict[message.author.id] = datetime.now(timezone.utc)

    await bot.process_commands(message)

# --- Háttérfeladat ---
@tasks.loop(seconds=CHECK_INTERVAL_SECONDS)
async def scanner_task():
    now = datetime.now(timezone.utc)

    for guild_id in GUILDS:
        guild = bot.get_guild(guild_id)
        if not guild:
            continue

        active_role = guild.get_role(ACTIVE_ROLE_ID)
        inactive_role = guild.get_role(INACTIVE_ROLE_ID)

        guild_last_seen = last_seen.setdefault(guild_id, {})

        for member in guild.members:
            if member.bot:
                continue

            last = guild_last_seen.get(member.id, member.joined_at)
            if last is None:
                last = member.joined_at

            inactive = last < now - timedelta(hours=INACTIVE_THRESHOLD_HOURS)

            try:
                if inactive:
                    if inactive_role and inactive_role not in member.roles:
                        await member.add_roles(inactive_role, reason="Inaktív")
                    if active_role and active_role in member.roles:
                        await member.remove_roles(active_role, reason="Inaktív lett")
                else:
                    if active_role and active_role not in member.roles:
                        await member.add_roles(active_role, reason="Aktív")
                    if inactive_role and inactive_role in member.roles:
                        await member.remove_roles(inactive_role, reason="Aktív lett")
            except Exception as e:
                print(f"Hiba a {member} kezelésénél: {e}")

@scanner_task.before_loop
async def before_scanner():
    await bot.wait_until_ready()

TOKEN = os.getenv("DISCORD_TOKEN")

# --- Indítás ---
if __name__ == "__main__":
    if not TOKEN:
        print("⚠️ Add meg a bot tokened a TOKEN változóban!")
    else:
        bot.run(TOKEN)
