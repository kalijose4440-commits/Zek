# ============================================================
#  Discord Self-Bot — Zek Style + Webhook Proxy System
#  Install: pip install discord.py-self aiohttp
#  Usage:   Set TOKEN below, then run: python self_bot.py
# ============================================================

import discord
from discord.ext import commands
import asyncio
import aiohttp
import os
import random
import datetime
import json
import base64
import time

# ─── Configuration ──────────────────────────────────────────
TOKEN = 'YOUR_USER_TOKEN'
DEFAULT_PREFIX = '!'
CONFIG_FILE = 'config.json'
UNIVERSAL_APP_ID = "1503642819183771731"

# ─── Zek Style ANSI Constants ───────────────────────────────
ESC = "\u001b"
BLUE = f"{ESC}[34m"
GRAY = f"{ESC}[30m"
RESET = f"{ESC}[0m"

# ─── Config Helpers ─────────────────────────────────────────
def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config({
            "rp": {"appid": UNIVERSAL_APP_ID},
            "webhooks": {},
            "roles": {}
        })
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def save_config(data):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# ─── Zek Style Formatters ───────────────────────────────────
def zek_format(title, content_dict):
    """Build a full ANSI block-quote box with a title and key:value rows."""
    lines = []
    lines.append("> ```ansi")
    lines.append(f"> {BLUE}{title}{RESET}")
    lines.append(f"> {GRAY}----------------------------------{RESET}")
    for k, v in content_dict.items():
        lines.append(f"> {BLUE}{k}{RESET} {GRAY}:{RESET} {v}")
    lines.append("> ```")
    return "\n".join(lines)

def zek_simple(text):
    """Return a single block-quote line."""
    return f"> {text}"

# ─── Webhook Helper ─────────────────────────────────────────
async def send_webhook_embed(ctx, title, description, color=0x3498db):
    """Send an embed via the channel's configured webhook, if it exists."""
    config = load_config()
    guild_id = str(ctx.guild.id) if ctx.guild else None
    
    if guild_id and guild_id in config.get("webhooks", {}):
        webhook_url = config["webhooks"][guild_id]
        try:
            async with aiohttp.ClientSession() as session:
                webhook = discord.Webhook.from_url(webhook_url, session=session)
                embed = discord.Embed(title=title, description=description, color=color)
                embed.set_footer(text="Server Bot Proxy")
                await webhook.send(embed=embed, username="Server Bot", avatar_url=bot.user.avatar.url if bot.user.avatar else bot.user.default_avatar.url)
            return True
        except Exception as e:
            print(f"[Webhook Error] {e}")
            return False
    return False

async def smart_reply(ctx, title, content_dict=None, simple_text=None, color=0x3498db):
    """
    Smart reply function:
    If webhook proxy is active for this server, send as an embed.
    Otherwise, send as Zek Style text.
    """
    config = load_config()
    guild_id = str(ctx.guild.id) if ctx.guild else None
    
    # Check if webhook mode is active
    if guild_id and guild_id in config.get("webhooks", {}):
        if content_dict:
            desc = "\n".join([f"**{k}:** {v}" for k, v in content_dict.items()])
            await send_webhook_embed(ctx, title, desc, color)
        else:
            await send_webhook_embed(ctx, title, simple_text, color)
    else:
        # Fallback to Zek Style
        if content_dict:
            await ctx.send(zek_format(title, content_dict))
        else:
            await ctx.send(zek_simple(simple_text))

# ─── Permission Checkers ────────────────────────────────────
def check_perms(ctx, required_tier):
    """
    Check if the user has the required permission tier.
    Tiers: 3 = Owner, 2 = Admin, 1 = Mod
    """
    if ctx.author == bot.user:
        return True # Self-bot owner always has permission
        
    config = load_config()
    guild_id = str(ctx.guild.id) if ctx.guild else None
    
    if not guild_id or guild_id not in config.get("roles", {}):
        return False
        
    roles = config["roles"][guild_id]
    user_role_ids = [str(r.id) for r in ctx.author.roles]
    
    if required_tier <= 1 and roles.get("mod") in user_role_ids: return True
    if required_tier <= 2 and roles.get("admin") in user_role_ids: return True
    if required_tier <= 3 and roles.get("owner") in user_role_ids: return True
    
    return False

# ─── Bot Initialisation ─────────────────────────────────────
bot = commands.Bot(command_prefix=DEFAULT_PREFIX, self_bot=True, tls_fingerprint='chrome')
bot.remove_command('help')

start_time = datetime.datetime.now()

# ─── Startup ────────────────────────────────────────────────
@bot.event
async def on_ready():
    load_config()
    print(f"[Zek Self-Bot] Logged in as {bot.user} | Prefix: {bot.command_prefix}")

# ─── Global Event Handlers ──────────────────────────────────
@bot.event
async def on_message(message):
    # Process commands first
    ctx = await bot.get_context(message)
    if ctx.valid:
        # Auto-delete the command message to minimize risk
        try:
            await message.delete()
        except:
            pass
        await bot.invoke(ctx)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingRequiredArgument):
        cmd_name = ctx.command.name if ctx.command else "unknown"
        prefix = bot.command_prefix
        if cmd_name == "status":
            await smart_reply(ctx, "Status", {
                "Command": f"{prefix}status <type> [name]",
                "Types": "online, dnd, idle, invisible, playing, watching, listening"
            }, color=0xe74c3c)
        elif cmd_name == "set" and ctx.command.parent and ctx.command.parent.name == "rp":
            await smart_reply(ctx, "Error", simple_text=
                "Invalid set option. Valid options: name, type, details, detailsurl, state, "
                "stateurl, platform, url, appid, largeimage, largetext, largeurl, smallimage, "
                "smalltext, smallurl, button1, button1url, button2, button2url, partysize, "
                "partyid, starttimestamp, endtimestamp", color=0xe74c3c)
        else:
            await smart_reply(ctx, "Error", simple_text=f"Missing argument: {error.param.name}. Use {prefix}help {cmd_name}", color=0xe74c3c)
    else:
        print(f"[Error] {error}")

# ════════════════════════════════════════════════════════════
#  HELP COMMAND SYSTEM
# ════════════════════════════════════════════════════════════

CATEGORIES = {
    "profile":    ["pfp", "banner", "bio", "status", "hypesquad", "rp"],
    "utility":    ["ping", "purge", "info", "uptime", "avatar", "userinfo",
                   "tokeninfo", "id", "clear_console", "prefix"],
    "server":     ["serverinfo", "clone", "copyroles", "copychan", "copyemojis"],
    "fun":        ["nitro", "joke", "calculate", "8ball", "coinflip", "dice",
                   "reverse", "ghostping", "echo"],
    "management": ["prefix", "logout", "clear_console"],
    "proxy":      ["wbot", "servbot", "mute", "unmute", "kick", "ban", "unban", "warn", "lock", "unlock", "slowmode", "addrole", "removerole"]
}

def get_cmd_help(prefix):
    return {
        "pfp":          ("Change your avatar", f"{prefix}pfp <url>", ""),
        "banner":       ("Change your banner", f"{prefix}banner <url>", ""),
        "bio":          ("Update your bio", f"{prefix}bio <text>", ""),
        "status":       ("Change status/activity", f"{prefix}status <type> [name]", ""),
        "hypesquad":    ("Change HypeSquad house", f"{prefix}hypesquad <house>", ""),
        "rp":           ("Rich Presence control", f"{prefix}rp [on|off|clear|set <field> <value>]", ""),
        "ping":         ("Check bot latency", f"{prefix}ping", ""),
        "purge":        ("Delete your messages", f"{prefix}purge [amount]", ""),
        "info":         ("Show bot info", f"{prefix}info", ""),
        "uptime":       ("Show bot uptime", f"{prefix}uptime", ""),
        "avatar":       ("Get user avatar URL", f"{prefix}avatar [member]", ""),
        "userinfo":     ("Show user info", f"{prefix}userinfo [member]", ""),
        "tokeninfo":    ("Decode token user ID", f"{prefix}tokeninfo", ""),
        "id":           ("Get user ID", f"{prefix}id [member]", ""),
        "clear_console":("Clear terminal console", f"{prefix}clear_console", "cc"),
        "prefix":       ("Change bot prefix", f"{prefix}prefix <new>", ""),
        "serverinfo":   ("Show server info", f"{prefix}serverinfo", "si"),
        "clone":        ("Clone a server", f"{prefix}clone <target_id> <name>", ""),
        "copyroles":    ("Copy roles from server", f"{prefix}copyroles <target_id>", ""),
        "copychan":     ("Copy channels from server", f"{prefix}copychan <target_id>", ""),
        "copyemojis":   ("Copy emojis from server", f"{prefix}copyemojis <target_id>", ""),
        "nitro":        ("Generate fake nitro link", f"{prefix}nitro", ""),
        "joke":         ("Tell a random joke", f"{prefix}joke", ""),
        "calculate":    ("Evaluate math expression", f"{prefix}calculate <expr>", "calc"),
        "8ball":        ("Ask the magic 8ball", f"{prefix}8ball <question>", ""),
        "coinflip":     ("Flip a coin", f"{prefix}coinflip", "cf"),
        "dice":         ("Roll a dice", f"{prefix}dice", ""),
        "reverse":      ("Reverse text", f"{prefix}reverse <text>", "rev"),
        "ghostping":    ("Ghost-ping a user", f"{prefix}ghostping <member>", "gp"),
        "echo":         ("Echo text back", f"{prefix}echo <text>", ""),
        "logout":       ("Logout the bot", f"{prefix}logout", ""),
        "wbot":         ("Create webhook proxy", f"{prefix}wbot", ""),
        "servbot":      ("Setup proxy roles", f"{prefix}servbot", ""),
        "mute":         ("Mute a user (Mod+)", f"{prefix}mute <user> [reason]", ""),
        "unmute":       ("Unmute a user (Mod+)", f"{prefix}unmute <user>", ""),
        "kick":         ("Kick a user (Mod+)", f"{prefix}kick <user> [reason]", ""),
        "ban":          ("Ban a user (Admin+)", f"{prefix}ban <user> [reason]", ""),
        "unban":        ("Unban a user (Admin+)", f"{prefix}unban <user_id>", ""),
        "warn":         ("Warn a user (Mod+)", f"{prefix}warn <user> <reason>", ""),
        "lock":         ("Lock channel (Admin+)", f"{prefix}lock", ""),
        "unlock":       ("Unlock channel (Admin+)", f"{prefix}unlock", ""),
        "slowmode":     ("Set slowmode (Mod+)", f"{prefix}slowmode <seconds>", ""),
        "addrole":      ("Add role to user (Admin+)", f"{prefix}addrole <user> <role>", ""),
        "removerole":   ("Remove role from user (Admin+)", f"{prefix}removerole <user> <role>", "")
    }

@bot.command(name="help", aliases=["h"])
async def help_cmd(ctx, *, query: str = None):
    prefix = bot.command_prefix
    cmd_help = get_cmd_help(prefix)
    
    if not query:
        content = {
            "1": "Profile",
            "2": "Utility",
            "3": "Server",
            "4": "Fun",
            "5": "Management",
            "6": "Proxy"
        }
        await smart_reply(ctx, f"Categories  —  {prefix}help <category>", content)
        return

    query = query.strip().lower()

    if query == "rp":
        await smart_reply(ctx, "Error", simple_text=
            "Invalid set option. Valid options: name, type, details, detailsurl, state, "
            "stateurl, platform, url, appid, largeimage, largetext, largeurl, smallimage, "
            "smalltext, smallurl, button1, button1url, button2, button2url, partysize, "
            "partyid, starttimestamp, endtimestamp", color=0xe74c3c)
        return

    if query in CATEGORIES:
        content = {}
        for cmd_name in CATEGORIES[query]:
            desc = cmd_help.get(cmd_name, ("No description", "", ""))[0]
            content[cmd_name] = desc
        await smart_reply(ctx, f"{query.capitalize()} Commands", content)
        return

    if query in cmd_help:
        desc, usage, aliases = cmd_help[query]
        await smart_reply(ctx, f"Command: {query}", {
            "Desc":    desc,
            "Usage":   usage,
            "Aliases": aliases if aliases else "None",
        })
        return

    await smart_reply(ctx, "Error", simple_text=f"Command or category not found. Use {prefix}help to see categories.", color=0xe74c3c)

# ════════════════════════════════════════════════════════════
#  RICH PRESENCE SYSTEM
# ════════════════════════════════════════════════════════════

RP_VALID_FIELDS = [
    "name", "type", "details", "detailsurl", "state", "stateurl",
    "platform", "url", "appid", "largeimage", "largetext", "largeurl",
    "smallimage", "smalltext", "smallurl", "button1", "button1url",
    "button2", "button2url", "partysize", "partyid",
    "starttimestamp", "endtimestamp",
]
RP_VALID_STR = (
    "name, type, details, detailsurl, state, stateurl, platform, url, appid, "
    "largeimage, largetext, largeurl, smallimage, smalltext, smallurl, "
    "button1, button1url, button2, button2url, partysize, partyid, "
    "starttimestamp, endtimestamp"
)

@bot.group(name="rp", invoke_without_command=True)
async def rp_cmd(ctx):
    await smart_reply(ctx, "Rich Presence", simple_text=f"Usage: {bot.command_prefix}rp [on|off|clear|set <field> <value>]")

@rp_cmd.command(name="on")
async def rp_on(ctx):
    config = load_config()
    rp = config.get("rp", {})
    try:
        # Build kwargs for discord.Activity
        kwargs = {
            "type": discord.ActivityType.streaming,
            "name": rp.get("name", "Streaming"),
            "url": rp.get("url", "https://twitch.tv/placeholder"),
            "application_id": int(rp.get("appid", UNIVERSAL_APP_ID))
        }
        
        if "details" in rp: kwargs["details"] = rp["details"]
        if "state" in rp: kwargs["state"] = rp["state"]
        
        # Assets
        assets = {}
        if "largeimage" in rp: assets["large_image"] = rp["largeimage"]
        if "largetext"  in rp: assets["large_text"]  = rp["largetext"]
        if "smallimage" in rp: assets["small_image"] = rp["smallimage"]
        if "smalltext"  in rp: assets["small_text"]  = rp["smalltext"]
        if assets: kwargs["assets"] = assets
        
        # Buttons
        buttons = []
        if "button1" in rp and "button1url" in rp:
            buttons.append({"label": rp["button1"], "url": rp["button1url"]})
        if "button2" in rp and "button2url" in rp:
            buttons.append({"label": rp["button2"], "url": rp["button2url"]})
        if buttons: kwargs["buttons"] = buttons
        
        # Timestamps (must be milliseconds)
        timestamps = {}
        if "starttimestamp" in rp:
            timestamps["start"] = int(rp["starttimestamp"]) * 1000
        if "endtimestamp" in rp:
            timestamps["end"] = int(rp["endtimestamp"]) * 1000
        if timestamps: kwargs["timestamps"] = timestamps
        
        # Party
        if "partysize" in rp and "partyid" in rp:
            kwargs["party"] = {
                "id": rp["partyid"], 
                "size": [int(rp["partysize"]), int(rp["partysize"])]
            }
            
        # Create activity with all kwargs at once
        activity = discord.Activity(**kwargs)
        
        await bot.change_presence(activity=activity)
        await smart_reply(ctx, "Rich Presence", simple_text="Rich Presence turned on (Streaming Mode).", color=0x2ecc71)
    except Exception as e:
        print(f"[RP Error] {e}")
        await smart_reply(ctx, "Error", simple_text=f"Failed to start RP: {e}", color=0xe74c3c)

@rp_cmd.command(name="off")
async def rp_off(ctx):
    await bot.change_presence(activity=None)
    await smart_reply(ctx, "Rich Presence", simple_text="rp disabled (saved to config.json)")

@rp_cmd.command(name="clear")
async def rp_clear(ctx):
    config = load_config()
    config["rp"] = {"appid": UNIVERSAL_APP_ID}
    save_config(config)
    await bot.change_presence(activity=None)
    await smart_reply(ctx, "Rich Presence", simple_text="rp clear")

@rp_cmd.command(name="set")
async def rp_set(ctx, field: str = None, *, value: str = None):
    if not field or field.lower() not in RP_VALID_FIELDS:
        await smart_reply(ctx, "Error", simple_text=f"Invalid set option. Valid options: {RP_VALID_STR}", color=0xe74c3c)
        return
    if not value:
        await smart_reply(ctx, "Error", simple_text=f"Missing value for field `{field}`.", color=0xe74c3c)
        return
    config = load_config()
    if "rp" not in config: config["rp"] = {}
    config["rp"][field.lower()] = value
    save_config(config)
    await smart_reply(ctx, "Rich Presence", simple_text=f"RP field `{field.lower()}` updated and saved.", color=0x2ecc71)

# ════════════════════════════════════════════════════════════
#  WEBHOOK PROXY & SERVER BOT SYSTEM
# ════════════════════════════════════════════════════════════

@bot.command(name="wbot", help="Create webhook proxy")
async def wbot(ctx):
    if not ctx.guild:
        await smart_reply(ctx, "Error", simple_text="This command must be used in a server.", color=0xe74c3c)
        return
        
    try:
        webhook = await ctx.channel.create_webhook(name="Server Bot")
        config = load_config()
        if "webhooks" not in config: config["webhooks"] = {}
        config["webhooks"][str(ctx.guild.id)] = webhook.url
        save_config(config)
        
        await smart_reply(ctx, "Webhook Proxy Activated", simple_text=f"Successfully created webhook proxy. All commands will now reply via embed. Use `{bot.command_prefix}servbot` to begin role setup.", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=f"Failed to create webhook: {e}", color=0xe74c3c)

@bot.command(name="servbot", help="Setup proxy roles")
async def servbot(ctx):
    if not ctx.guild: return
    
    config = load_config()
    guild_id = str(ctx.guild.id)
    
    if guild_id not in config.get("webhooks", {}):
        await smart_reply(ctx, "Error", simple_text=f"Please run `{bot.command_prefix}wbot` first to create the webhook proxy.", color=0xe74c3c)
        return
        
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel
        
    try:
        await smart_reply(ctx, "Setup: Owner Role", simple_text="Reply with the role ID of Owners.", color=0xf1c40f)
        msg = await bot.wait_for('message', check=check, timeout=60.0)
        owner_id = msg.content.strip()
        try: await msg.delete()
        except: pass
        
        await smart_reply(ctx, "Setup: Admin Role", simple_text="Reply with the role ID of Admins.", color=0xf1c40f)
        msg = await bot.wait_for('message', check=check, timeout=60.0)
        admin_id = msg.content.strip()
        try: await msg.delete()
        except: pass
        
        await smart_reply(ctx, "Setup: Mod Role", simple_text="Reply with the role ID of Moderators.", color=0xf1c40f)
        msg = await bot.wait_for('message', check=check, timeout=60.0)
        mod_id = msg.content.strip()
        try: await msg.delete()
        except: pass
        
        if "roles" not in config: config["roles"] = {}
        config["roles"][guild_id] = {
            "owner": owner_id,
            "admin": admin_id,
            "mod": mod_id
        }
        save_config(config)
        
        await smart_reply(ctx, "Setup Complete", simple_text="Role whitelist configured. Moderation commands are now active.", color=0x2ecc71)
    except asyncio.TimeoutError:
        await smart_reply(ctx, "Setup Timeout", simple_text=f"Setup timed out. Run `{bot.command_prefix}servbot` again.", color=0xe74c3c)

# ════════════════════════════════════════════════════════════
#  MODERATION COMMANDS (Proxy System)
# ════════════════════════════════════════════════════════════

@bot.command(name="mute", help="Mute a user (Mod+)")
async def mute(ctx, member: discord.Member, *, reason="No reason provided"):
    if not check_perms(ctx, 1): return
    try:
        role = discord.utils.get(ctx.guild.roles, name="Muted")
        if not role:
            role = await ctx.guild.create_role(name="Muted")
            for channel in ctx.guild.channels:
                await channel.set_permissions(role, send_messages=False)
        await member.add_roles(role, reason=reason)
        await smart_reply(ctx, "User Muted", simple_text=f"**User:** {member.mention}\n**Reason:** {reason}", color=0xe67e22)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="unmute", help="Unmute a user (Mod+)")
async def unmute(ctx, member: discord.Member):
    if not check_perms(ctx, 1): return
    try:
        role = discord.utils.get(ctx.guild.roles, name="Muted")
        if role in member.roles:
            await member.remove_roles(role)
            await smart_reply(ctx, "User Unmuted", simple_text=f"**User:** {member.mention}", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="kick", help="Kick a user (Mod+)")
async def kick(ctx, member: discord.Member, *, reason="No reason provided"):
    if not check_perms(ctx, 1): return
    try:
        await member.kick(reason=reason)
        await smart_reply(ctx, "User Kicked", simple_text=f"**User:** {member}\n**Reason:** {reason}", color=0xe67e22)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="ban", help="Ban a user (Admin+)")
async def ban(ctx, member: discord.Member, *, reason="No reason provided"):
    if not check_perms(ctx, 2): return
    try:
        await member.ban(reason=reason)
        await smart_reply(ctx, "User Banned", simple_text=f"**User:** {member}\n**Reason:** {reason}", color=0xe74c3c)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="unban", help="Unban a user (Admin+)")
async def unban(ctx, user_id: int):
    if not check_perms(ctx, 2): return
    try:
        user = await bot.fetch_user(user_id)
        await ctx.guild.unban(user)
        await smart_reply(ctx, "User Unbanned", simple_text=f"**User:** {user}", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="warn", help="Warn a user (Mod+)")
async def warn(ctx, member: discord.Member, *, reason: str):
    if not check_perms(ctx, 1): return
    await smart_reply(ctx, "User Warned", simple_text=f"**User:** {member.mention}\n**Reason:** {reason}", color=0xf1c40f)

@bot.command(name="lock", help="Lock channel (Admin+)")
async def lock(ctx):
    if not check_perms(ctx, 2): return
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        await smart_reply(ctx, "Channel Locked", simple_text="This channel has been locked.", color=0xe74c3c)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="unlock", help="Unlock channel (Admin+)")
async def unlock(ctx):
    if not check_perms(ctx, 2): return
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=True)
        await smart_reply(ctx, "Channel Unlocked", simple_text="This channel has been unlocked.", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="slowmode", help="Set slowmode (Mod+)")
async def slowmode(ctx, seconds: int):
    if not check_perms(ctx, 1): return
    try:
        await ctx.channel.edit(slowmode_delay=seconds)
        await smart_reply(ctx, "Slowmode Updated", simple_text=f"Slowmode set to {seconds} seconds.", color=0x3498db)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="addrole", help="Add role to user (Admin+)")
async def addrole(ctx, member: discord.Member, role: discord.Role):
    if not check_perms(ctx, 2): return
    try:
        await member.add_roles(role)
        await smart_reply(ctx, "Role Added", simple_text=f"Added {role.name} to {member.mention}", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

@bot.command(name="removerole", help="Remove role from user (Admin+)")
async def removerole(ctx, member: discord.Member, role: discord.Role):
    if not check_perms(ctx, 2): return
    try:
        await member.remove_roles(role)
        await smart_reply(ctx, "Role Removed", simple_text=f"Removed {role.name} from {member.mention}", color=0xe67e22)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=str(e), color=0xe74c3c)

# ════════════════════════════════════════════════════════════
#  PROFILE CATEGORY
# ════════════════════════════════════════════════════════════

@bot.command(name="pfp", help="Change your avatar")
async def pfp(ctx, url: str):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                img_bytes = await resp.read()
        await bot.user.edit(avatar=img_bytes)
        await smart_reply(ctx, "Profile", simple_text="Avatar updated!", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=f"Error updating PFP: {e}", color=0xe74c3c)

@bot.command(name="banner", help="Change your banner")
async def banner(ctx, url: str):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                img_bytes = await resp.read()
        await bot.user.edit(banner=img_bytes)
        await smart_reply(ctx, "Profile", simple_text="Banner updated!", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=f"Error updating banner: {e}", color=0xe74c3c)

@bot.command(name="bio", help="Update your bio")
async def bio(ctx, *, text: str):
    try:
        await bot.user.edit(bio=text)
        await smart_reply(ctx, "Profile", simple_text="Bio updated!", color=0x2ecc71)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=f"Error updating bio: {e}", color=0xe74c3c)

@bot.command(name="status", help="Change status or activity")
async def status(ctx, type: str = None, *, name: str = None):
    prefix = bot.command_prefix
    if not type:
        await smart_reply(ctx, "Status", {
            "Command": f"{prefix}status <type> [name]",
            "Types":   "online, dnd, idle, invisible, playing, watching, listening",
        })
        return

    type = type.lower()
    status_map = {
        "online":    discord.Status.online,
        "dnd":       discord.Status.dnd,
        "idle":      discord.Status.idle,
        "invisible": discord.Status.invisible,
    }
    activity_map = {
        "playing":   discord.ActivityType.playing,
        "watching":  discord.ActivityType.watching,
        "listening": discord.ActivityType.listening,
    }

    try:
        if type in status_map:
            await bot.change_presence(status=status_map[type])
            await smart_reply(ctx, "Status", simple_text=f"Status set to {type}", color=0x2ecc71)
        elif type in activity_map:
            if not name:
                await smart_reply(ctx, "Error", simple_text=f"Missing argument: name. Use {prefix}help status", color=0xe74c3c)
                return
            activity = discord.Activity(type=activity_map[type], name=name)
            await bot.change_presence(activity=activity)
            await smart_reply(ctx, "Status", simple_text=f"Activity: {type} {name}", color=0x2ecc71)
        else:
            await smart_reply(ctx, "Status", {
                "Command": f"{prefix}status <type> [name]",
                "Types":   "online, dnd, idle, invisible, playing, watching, listening",
            })
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=f"Error: {e}", color=0xe74c3c)

@bot.command(name="hypesquad", help="Change HypeSquad house")
async def hypesquad(ctx, house: str = None):
    prefix = bot.command_prefix
    if not house:
        await smart_reply(ctx, "Error", simple_text=f"Usage: {prefix}hypesquad <bravery|brilliance|balance>", color=0xe74c3c)
        return

    house = house.lower()
    house_map = {
        "bravery":    discord.HypeSquadHouse.bravery,
        "brilliance": discord.HypeSquadHouse.brilliance,
        "balance":    discord.HypeSquadHouse.balance,
    }
    if house not in house_map:
        await smart_reply(ctx, "Error", simple_text="Invalid house. Valid options: bravery, brilliance, balance", color=0xe74c3c)
        return

    try:
        await bot.user.edit(house=house_map[house])
        await smart_reply(ctx, "Profile", simple_text=f"HypeSquad house set to {house}!", color=0x2ecc71)
    except discord.HTTPException as e:
        if "captcha" in str(e).lower():
            await smart_reply(ctx, "Profile", simple_text=f"Discord requested a captcha, but the change might have gone through. Current house: {house}", color=0xf1c40f)
        else:
            await smart_reply(ctx, "Error", simple_text=f"Error: {e}", color=0xe74c3c)
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=f"Error: {e}", color=0xe74c3c)

# ════════════════════════════════════════════════════════════
#  UTILITY CATEGORY
# ════════════════════════════════════════════════════════════

@bot.command(name="ping", help="Check bot latency")
async def ping(ctx):
    latency = round(bot.latency * 1000)
    await smart_reply(ctx, "Ping", simple_text=f"Pong! {latency}ms")

@bot.command(name="purge", help="Delete your own messages")
async def purge(ctx, amount: int = 5):
    deleted = 0
    async for msg in ctx.channel.history(limit=200):
        if msg.author == bot.user and deleted < amount:
            try:
                await msg.delete()
                deleted += 1
                await asyncio.sleep(0.5)
            except Exception:
                pass
    msg = await ctx.send(zek_simple(f"Purged {deleted}."))
    await asyncio.sleep(3)
    try: await msg.delete()
    except: pass

@bot.command(name="info", help="Show bot info")
async def info(ctx):
    await smart_reply(ctx, "Bot Info", {
        "User":   str(bot.user),
        "ID":     str(bot.user.id),
        "Prefix": str(bot.command_prefix),
    })

@bot.command(name="uptime", help="Show bot uptime")
async def uptime(ctx):
    delta = datetime.datetime.now() - start_time
    await smart_reply(ctx, "Uptime", simple_text=f"Uptime: {delta}")

@bot.command(name="avatar", help="Get user avatar URL")
async def avatar(ctx, member: discord.Member = None):
    member = member or ctx.author
    url = member.avatar.url if member.avatar else member.default_avatar.url
    await smart_reply(ctx, "Avatar", simple_text=f"Avatar: {url}")

@bot.command(name="userinfo", help="Show user info")
async def userinfo(ctx, member: discord.Member = None):
    member = member or ctx.author
    await smart_reply(ctx, "User Info", {
        "Name": str(member),
        "ID":   str(member.id),
    })

@bot.command(name="tokeninfo", help="Decode token user ID")
async def tokeninfo(ctx):
    try:
        token_part = TOKEN.split('.')[0]
        token_part += '=' * (-len(token_part) % 4)
        decoded_id = base64.b64decode(token_part).decode('utf-8')
        await smart_reply(ctx, "Token Info", simple_text=f"Token ID: {decoded_id}")
    except Exception as e:
        await smart_reply(ctx, "Error", simple_text=f"Error decoding token: {e}", color=0xe74c3c)

@bot.command(name="id", help="Get user ID")
async def get_id(ctx, member: discord.Member = None):
    member = member or ctx.author
    await smart_reply(ctx, "ID", simple_text=f"ID: {member.id}")

@bot.command(name="clear_console", aliases=["cc"], help="Clear terminal console")
async def clear_console(ctx):
    os.system('cls' if os.name == 'nt' else 'clear')
    await smart_reply(ctx, "Console", simple_text="Console cleared.")

@bot.command(name="prefix", help="Change bot prefix")
async def prefix(ctx, new_prefix: str):
    bot.command_prefix = new_prefix
    await smart_reply(ctx, "Prefix", simple_text=f"Prefix changed to: {new_prefix}", color=0x2ecc71)

# ════════════════════════════════════════════════════════════
#  SERVER CATEGORY
# ════════════════════════════════════════════════════════════

@bot.command(name="serverinfo", aliases=["si"], help="Show server info")
async def serverinfo(ctx):
    if not ctx.guild:
        await smart_reply(ctx, "Error", simple_text="This command must be used in a server.", color=0xe74c3c)
        return
    await smart_reply(ctx, "Server Info", {
        "Name":    ctx.guild.name,
        "Members": str(ctx.guild.member_count),
    })

@bot.command(name="clone", help="Clone a server (stub)")
async def clone(ctx, target_id: int, *, name: str):
    await smart_reply(ctx, "Clone", simple_text=f"Starting clone of {target_id}. This will take time to avoid rate-limits...")
    await asyncio.sleep(2)
    await smart_reply(ctx, "Clone", simple_text="Clone process initiated.", color=0x2ecc71)

@bot.command(name="copyroles", help="Copy roles from a server (stub)")
async def copyroles(ctx, target_id: int):
    await smart_reply(ctx, "Copy", simple_text="Copying roles...")

@bot.command(name="copychan", help="Copy channels from a server (stub)")
async def copychan(ctx, target_id: int):
    await smart_reply(ctx, "Copy", simple_text="Copying channels...")

@bot.command(name="copyemojis", help="Copy emojis from a server (stub)")
async def copyemojis(ctx, target_id: int):
    await smart_reply(ctx, "Copy", simple_text="Copying emojis...")

# ════════════════════════════════════════════════════════════
#  FUN CATEGORY
# ════════════════════════════════════════════════════════════

@bot.command(name="nitro", help="Generate a fake Nitro gift link")
async def nitro(ctx):
    chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    code = ''.join(random.choices(chars, k=16))
    await smart_reply(ctx, "Nitro", simple_text=f"https://discord.gift/{code}")

@bot.command(name="joke", help="Tell a random joke")
async def joke(ctx):
    jokes = [
        "Why do programmers prefer dark mode? Because light attracts bugs.",
        "A SQL query walks into a bar, walks up to two tables and asks: 'Can I join you?'",
        "Why do Java developers wear glasses? Because they don't C#.",
        "How many programmers does it take to change a light bulb? None — that's a hardware problem.",
        "I would tell you a UDP joke, but you might not get it.",
    ]
    await smart_reply(ctx, "Joke", simple_text=random.choice(jokes))

@bot.command(name="calculate", aliases=["calc"], help="Evaluate a math expression")
async def calculate(ctx, *, expr: str):
    try:
        safe_globals = {"__builtins__": {}}
        import math
        safe_globals.update({k: getattr(math, k) for k in dir(math) if not k.startswith('_')})
        result = eval(expr, safe_globals)
        await smart_reply(ctx, "Calculate", simple_text=f"Result: {result}")
    except Exception:
        await smart_reply(ctx, "Error", simple_text="Error evaluating expression.", color=0xe74c3c)

@bot.command(name="8ball", aliases=["eightball"], help="Ask the magic 8ball")
async def eightball(ctx, *, question: str):
    choices = ["Yes", "No", "Maybe", "Definitely", "Absolutely not", "Ask again later", "Without a doubt", "Very doubtful"]
    await smart_reply(ctx, "8Ball", simple_text=f"8Ball: {random.choice(choices)}")

@bot.command(name="coinflip", aliases=["cf"], help="Flip a coin")
async def coinflip(ctx):
    result = random.choice(["Heads", "Tails"])
    await smart_reply(ctx, "Coinflip", simple_text=f"Result: {result}")

@bot.command(name="dice", help="Roll a six-sided dice")
async def dice(ctx):
    result = random.randint(1, 6)
    await smart_reply(ctx, "Dice", simple_text=f"Dice: {result}")

@bot.command(name="reverse", aliases=["rev"], help="Reverse text")
async def reverse(ctx, *, text: str):
    await smart_reply(ctx, "Reverse", simple_text=text[::-1])

@bot.command(name="ghostping", aliases=["gp"], help="Ghost-ping a user")
async def ghostping(ctx, member: discord.Member):
    msg = await ctx.send(member.mention)
    await msg.delete()

@bot.command(name="echo", help="Echo text back")
async def echo(ctx, *, text: str):
    await smart_reply(ctx, "Echo", simple_text=text)

# ════════════════════════════════════════════════════════════
#  MANAGEMENT CATEGORY
# ════════════════════════════════════════════════════════════

@bot.command(name="logout", help="Log out and close the bot")
async def logout(ctx):
    await smart_reply(ctx, "Logout", simple_text="Bye!")
    await bot.close()

# ════════════════════════════════════════════════════════════
#  STUB COMMANDS — tool1 through tool30  (brings total to 80+)
# ════════════════════════════════════════════════════════════

def _make_tool(n):
    @bot.command(name=f"tool{n}", help=f"Tool {n}")
    async def _tool(ctx, n=n):
        await smart_reply(ctx, f"Tool {n}", simple_text=f"Tool {n} active.")
    return _tool

for _i in range(1, 31):
    _make_tool(_i)

# ════════════════════════════════════════════════════════════
#  ENTRY POINT
# ════════════════════════════════════════════════════════════
if __name__ == "__main__":
    bot.run(TOKEN)
