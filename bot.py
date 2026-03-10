import discord
from discord.ext import commands, tasks
import pylxd
import sqlite3
import psutil  # For network monitoring
from datetime import datetime, timedelta

# ================= CONFIGURATION =================
TOKEN = 'YOUR_BOT_TOKEN_HERE'
ADMINS = [123456789012345678] 
LOG_CHANNEL_NAME = "dragon-logs"
# Threshold in MB per second to trigger a DDoS alert
DDOS_THRESHOLD_MB = 100 
# =================================================

client = pylxd.Client()
bot = commands.Bot(command_prefix="!", intents=discord.Intents.all(), help_command=None)

# --- Logging System ---
async def send_log(guild, title, description, color=0x00ffcc):
    channel = discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)
    if not channel and guild:
        overwrites = {guild.default_role: discord.PermissionOverwrite(read_messages=False)}
        channel = await guild.create_text_channel(LOG_CHANNEL_NAME, overwrites=overwrites)
    
    if channel:
        embed = discord.Embed(title=title, description=description, color=color, timestamp=datetime.now())
        await channel.send(embed=embed)

# --- DDoS Monitoring Task ---
@tasks.loop(seconds=5)
async def monitor_traffic():
    """Monitors network interfaces for unusual traffic spikes."""
    if not bot.is_ready(): return
    
    # Get initial bytes
    net1 = psutil.net_io_counters()
    await asyncio.sleep(1)
    # Get bytes after 1 second
    net2 = psutil.net_io_counters()
    
    # Calculate MB/s
    mb_s = (net2.bytes_recv - net1.bytes_recv) / (1024 * 1024)
    
    if mb_s > DDOS_THRESHOLD_MB:
        for guild in bot.guilds:
            await send_log(
                guild, 
                "🚨 DDoS ALERT", 
                f"**Incoming Traffic:** {mb_s:.2f} MB/s\n**Status:** Analyzing L4/L7 patterns...", 
                color=0xff0000
            )

# --- Updated Admin Help ---
@bot.command()
async def admin(ctx):
    if ctx.author.id not in ADMINS: return
    embed = discord.Embed(title="🛡️ DragonCloud | Staff Control", color=0xff3333)
    embed.add_field(name="Management", value="`!deploy`, `!renew`, `!vps purge`, `!vps all`")
    embed.add_field(name="Security", value=f"✅ **DDoS Monitor:** Active\n📈 **Threshold:** {DDOS_THRESHOLD_MB} MB/s", inline=False)
    embed.add_field(name="Logging", value=f"📡 **Logs:** #{LOG_CHANNEL_NAME}", inline=False)
    await ctx.send(embed=embed)

# --- Bot Events ---
@bot.event
async def on_ready():
    # Database Initialization
    conn = sqlite3.connect('dragoncloud.db')
    conn.execute("CREATE TABLE IF NOT EXISTS vps_data (name TEXT PRIMARY KEY, expiry TEXT, owner_id INTEGER)")
    conn.close()
    
    # Start Background Tasks
    if not monitor_traffic.is_running():
        monitor_traffic.start()
        
    print(f"DragonCloud Full Suite Online.")

# (Include all previous commands: freevps, manage, backup, restore, etc.)

bot.run(TOKEN)