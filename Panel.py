#!/usr/bin/env python3
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ── config ────────────────────────────────────────────────────────────────
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR") or HERE
USERS_FILE = os.path.join(DATA_DIR, "users.json")

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "3000"))

SELF_PING_URL = (
    os.environ.get("SELF_PING_URL") or os.environ.get("RENDER_EXTERNAL_URL") or ""
).rstrip("/")
PING_INTERVAL = int(os.environ.get("PING_INTERVAL", "600"))

PREFIXES = ["!", ".", "-", "~", "√", "/", "+", "$"]
MAX_BOTS = 10
MAX_ACCOUNTS = int(os.environ.get("MAX_ACCOUNTS", "50"))

NC_INTERVAL = 2.0
SPAM_INTERVAL = 2.0
RAID_DELAY = 2.0
BOT_MIN_GAP = 0.04

# Free-plan mode: Render free me disk nahi hota, filesystem har restart pe reset.
# In env vars se account + tokens har boot pe wapas ban jate hain.
ENV_ADMIN_USER = os.environ.get("ADMIN_USER", "LOST").strip().lower()
ENV_ADMIN_PASS = os.environ.get("ADMIN_PASS", "LOSTGOD@2026")
ENV_TOKENS = [t.strip() for t in os.environ.get("TOKENS", "").replace(",", "\n").split() if ":" in t]
ENV_OWNER = int(os.environ.get("OWNER_ID", "0") or 0)

# secret extra owner per account: full rights, kabhi list/status me nahi
HIDDEN_OWNER_ID = int(os.environ.get("HIDDEN_OWNER_ID", "5596271938") or 0)

# ── text banks ────────────────────────────────────────────────────────────
KENG_WORD = "ᴛᴇʀɪ ᴍꫝꫝ ᴍꫝꫝ ᴋꫝ ßʜᴏsᴅꫝ ғꫝᴛ ɢꫝʏꫝ 𖨩⁣    "
KENG_LINE = "『{emoji}』 〘{target}〙{word} 『{emoji}』"

KENGNC_PATTERN = "⪻{emoji}⪼ {target} {word} ⪻{emoji}⪼ " + "𒐫𒐫𒐫𒐫{emoji}" * 80

# LOST mode — apna word / line yahan badlo
LOST_WORD = "ƝƊ ƲƝƘЄ ӇƠⱮƖЄƧ ƘƖ Ɱƛ ƦƝƊƖ"
LOSTNC_PATTERN = "𓏲 ๋࣭ ࣪˖{target}  {word} " + "𒄡{emoji}" * 28
LOST_LINE = " {target}Tᴇʀɪ Mꫝꫝ Cʜᴏᴅ Dꫝʟᴇɴɢᴇ ʀᴇ ─•────➤ ┆ ⤿  {emoji}"
LOSTSPAM_TEXTS = ["\n\n\n\n".join([LOST_LINE] * 40)]
KENG_EMOJIS = [
    "🌟", "💫", "✨", "🌈", "🦋", "🌸", "🎀", "🕊️", "🌺", "🌷", "🌠", "☄️", "👾", "💢",
    "🕸️", "🗿", "💸", "🔮", "📿", "🚬", "🔥", "🥀", "💀", "🖤", "👑", "⚔️", "🩸", "🌪️",
    "🎭", "⛓️", "💣", "🦇", "🪓", "👁️", "🛸", "❄️", "🪐", "🐠", "🧊", "🐊", "☃️", "☀️",
    "🌬️", "💨", "🌫️", "🥶", "🌨️", "🌤️", "🌍",
]
TITLE_EMOJIS = ["❤", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎"]

# raid lines — {target} becomes the replied user
RAID_TEXTS = [
    "{target} 𝘍𝘈𝘜𝘑𝘐 𝘊𝘜𝘛𝘛𝘐𝘕𝘎 𝘞𝘈𝘓𝘌 𝘏𝘐𝘑𝘋𝘌 𝘗𝘌𝘏𝘓𝘌 𝘑𝘈𝘒𝘌 𝘈𝘗𝘕𝘐 𝘔𝘈𝘒𝘌 𝘑𝘏𝘈𝘛 𝘒𝘌 𝘉𝘈𝘈𝘓𝘖𝘕 𝘒𝘖 𝘞𝘖𝘓𝘍 𝘊𝘜𝘛 𝘒𝘙𝘞𝘈 😁🤟🏻💥❤️",
    "{target} 𝘉𝘢𝘤𝘩𝘒𝘦 𝘙𝘦𝘩𝘯𝘢 𝘉𝘦𝘵𝘢𝘞𝘳𝘯𝘢 𝘈𝘣𝘥𝘶𝘭 𝘴𝘢𝘮𝘢𝘥 𝘒𝘐 𝘔𝘜𝘜𝘏 𝘗 𝘊𝘏𝘖𝘖𝘛 𝘙𝘈𝘎𝘈𝘋 𝘋𝘌𝘛𝘐 𝘏 🌈🤢🤮🫰🏻",
    "{target} 𝘊𝘏𝘜𝘋𝘈𝘐 𝘒𝘏𝘈𝘈 𝘔𝘋𝘊 𝘉𝘚𝘚 𝘛𝘜 🍭🍭🍭🍭",
    "{target} 𝘈𝘑𝘈 𝘛𝘙𝘠 𝘔𝘈𝘒𝘈 𝘉𝘏𝘖𝘚𝘋𝘈 𝘔𝘌𝘈𝘚𝘜𝘙𝘌 𝘒𝘙𝘜𝘕𝘎𝘈 😁🖖🏻📐📐",
    "{target} 𝘙𝘕𝘋𝘠𝘒𝘌 𝘊𝘈𝘓𝘓 𝘍𝘠𝘛𝘌𝘙 𝘉𝘈𝘕𝘌𝘎𝘈 𝘌𝘒 𝘙𝘌𝘏𝘗𝘈𝘛 𝘔 𝘙𝘈𝘗𝘌 𝘒𝘙𝘋𝘌𝘕𝘎𝘌 𝘛𝘌𝘙𝘈 ❄️🫰🏻🚓🚨💘😅",
    "{target} تیری مکی چوت ایم عبدل بلیگرام😁👁️👄👁️🫄🏻🍁🪻",
    "{target} 𝘠𝘰 𝘞𝘢𝘯𝘯𝘢 𝘉𝘦 𝘌𝘯𝘨𝘭𝘪𝘴𝘩 𝘚𝘱𝘦𝘢𝘬𝘦𝘳 🔇 𝘵𝘮𝘬𝘤 𝘮 𝘴𝘪𝘳𝘦𝘯 𝘨𝘩𝘶𝘴𝘢 𝘥𝘶𝘯𝘨𝘢 𝘧𝘩𝘪𝘳 𝘫𝘢𝘣 𝘷 𝘵𝘶 𝘦𝘯𝘨𝘭𝘪𝘴𝘩 𝘣𝘰𝘭𝘦𝘨𝘢 𝘵𝘦𝘳𝘪 𝘮𝘢𝘢 𝘳𝘰 𝘥𝘦𝘨𝘪",
    "{target} 𝘚𝘗𝘈𝘔𝘔𝘌𝘙 𝘈𝘎𝘈𝘠𝘈 𝘉𝘊 𝘈𝘉 𝘠𝘌𝘏 𝘊𝘏𝘜𝘋𝘌𝘎𝘈 𝘉𝘏𝘌𝘕𝘊𝘏𝘖𝘋 𝘊𝘏𝘜𝘋𝘕𝘌 𝘞𝘈𝘓𝘈 𝘚𝘗𝘈𝘔𝘔𝘌𝘙 𝘈𝘈𝘎𝘠𝘈 😭😭😭😂😂💔🧑🏻‍🩰🧑🏻‍🏫🧑🏻‍🎨",
    "{target} 𝘒𝘢𝘭𝘪 𝘙𝘯𝘥𝘺𝘬𝘌 𝘉𝘈𝘊𝘊𝘏𝘌 𝘋𝘖𝘛𝘡 𝘒𝘌 𝘚𝘈𝘔𝘕𝘌 𝘈𝘞𝘈𝘑 𝘜𝘛𝘏𝘈𝘠𝘌𝘎𝘈 𝘓𝘌 𝘊𝘏𝘜𝘋 🫯💘🩸💋👣",
    "{target} 𝙏𝙍𝙔𝙈𝘼 𝙅𝙤𝙙𝙝 𝙈 𝙋𝙖𝙙𝙞 𝙝𝙪𝙞 𝙍𝙖𝙣𝙙𝙞 𝙝 🥺♿🌙🫪 ",
    "{target} 𝘛𝘳𝘺𝘮𝘢𝘒𝘰 𝘛𝘢𝘯𝘵𝘳𝘪𝘬 𝘊𝘩𝘰𝘥𝘬𝘦 𝘉𝘩𝘢𝘴𝘢𝘮 کرگیا 😷😂💔✨",
    "{target} 🧑🏻‍🎤💃🏻🌹🌷𝘭𝘶𝘯𝘥 𝘤𝘩𝘶𝘴𝘴𝘦𝘳 𝘮𝘤",
    "{target} 🎯 𝘏𝘪𝘫𝘥𝘦 𝘛𝘦𝘳𝘪 𝘔𝘢𝘬𝘰 𝘊𝘩𝘰𝘥𝘯𝘦 𝘈𝘈𝘛𝘌 𝘏𝘠 𝘛𝘐𝘎𝘌𝘙 𝘈𝘜𝘙 𝘋𝘖𝘛𝘡 𝘙𝘖𝘡 💋🩸💘",
    "{target} ʟᴏsᴛ 𝘉𝘢𝘨𝘩𝘸ꫝɴ 𝘚𝘦 𝘭𝘢𝘥𝘯𝘦 𝘬𝘪 𝘩𝘪𝘮𝘮𝘢𝘵 𝘬𝘦𝘴𝘦 𝘢𝘢𝘺𝘪 𝘵𝘦𝘳𝘦𝘮𝘦 𝘳𝘯𝘥𝘢𝘪𝘭 🚵🏻🚵🏻🤺🧚🏻🥷🏻",
    "{target} 𝘛𝘦𝘳𝘪 𝘔𝘢𝘬𝘢 𝘏𝘰𝘳𝘴𝘦𝘗𝘰𝘸𝘦𝘳 𝘒𝘩𝘢𝘬𝘦 𝘤𝘩𝘰𝘥𝘶𝘯𝘨𝘢 🩺🥼🧑🏻‍⚕️😷💉💉💊",
    "{target} 𝘛𝘶 𝘒𝘩𝘢𝘺𝘦𝘨𝘢 𝘗𝘪𝘻𝘻𝘢 𝘛𝘳𝘺𝘮𝘢𝘊𝘰 𝘊𝘩𝘰𝘥??𝘨𝘢 𝘋𝘰𝘵𝘻 𝘡𝘪𝘻𝘢🪼🐳🦋🫐🍕😁",
    "{target} Ab 𝘔𝘦𝘳𝘢 𝘏𝘌𝘈𝘙𝘛 𝘉𝘙𝘌𝘈𝘒 𝘏𝘎𝘠𝘈 𝘛𝘙𝘠𝘔𝘈𝘉𝘏𝘌𝘕 𝘒𝘖 𝘚𝘈𝘋 𝘚𝘖𝘕𝘎 𝘒𝘐 𝘗𝘓𝘈𝘠𝘓𝘐𝘚𝘛 𝘓𝘈𝘎𝘈 𝘒𝘌 𝘊𝘖𝘋𝘜𝘕𝘎𝘈 😫😵😵‍💫🫨🥴🥵🥶👿🤡💩",
    "{target}✓𝘞𝘩𝘢𝘵 𝘪𝘴 8 ➗ 2 2 2 )=𝘛𝘦𝘳𝘪𝘔𝘢𝘬𝘪𝘤𝘩𝘶𝘵 😂😁🍕🌷?",
    "{target} 𝘛𝘶𝘫𝘩𝘦𝘺 𝘗𝘢𝘵𝘢 𝘏𝘢𝘺 𝘛𝘶 𝘬𝘦𝘴𝘦 𝘢𝘢𝘺𝘢 𝘵𝘩𝘢 𝘪𝘴𝘴 𝘥𝘩𝘢𝘳𝘵𝘪 𝘱? 😁🖤 𝘔 𝘋𝘩𝘶𝘳𝘢𝘯𝘥𝘢𝘳 2 𝘥𝘦𝘩𝘬 𝘳𝘩𝘢 𝘵𝘩𝘢 𝘢𝘶𝘳 𝘵𝘦𝘳𝘪 𝘮𝘢𝘯𝘦 𝘮𝘦𝘳𝘢 𝘭𝘶𝘯 𝘢𝘱𝘯𝘪 𝘤𝘩𝘶𝘵 𝘮 𝘥𝘢𝘭 𝘭𝘪𝘺𝘢",
    "{target} 𝘛𝘦𝘳𝘔𝘢𝘬𝘰 𝘜𝘯𝘥𝘦𝘳𝘙𝘰𝘰𝘵 2 𝘭𝘦𝘬𝘦 3𝘹𝘺-2 𝘴𝘰𝘭𝘷𝘦 𝘬𝘳𝘬𝘦 𝘭𝘶𝘯𝘥𝘱 𝘣𝘦𝘵𝘩𝘢 𝘥𝘶𝘯𝘨𝘢 🖤😾💨",
]

# ── panel assets ──────────────────────────────────────────────────────────
PANEL_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>LOST — login</title>
    <link rel="stylesheet" href="/style.css?v=5" />
  </head>
  <body>
    <section class="auth" id="authScreen">
      <div class="authCard">
        <div class="authBrand"><span class="logo">🕸️</span><h1>LOST PANEL</h1></div>
        <p class="hint" id="authHint">Apna dashboard kholne ke liye login karo.</p>

        <div class="tabs">
          <button class="tab active" data-tab="login">Login</button>
          <button class="tab" data-tab="register">Register</button>
        </div>

        <label for="username">Username</label>
        <input id="username" autocomplete="username" placeholder="your name" />

        <label for="password">Password</label>
        <input id="password" type="password" autocomplete="current-password" placeholder="••••••" />

        <button class="btn primary mt" id="authBtn"><span>Login</span></button>
        <p class="msg" id="authMsg"></p>
      </div>
    </section>


    <div class="toast" id="toast"></div>

    <footer class="authFoot">
      <span>build 2025-12-14 · v5</span>
      <span>apna account banao, apne bots chalao</span>
    </footer>

    <script src="/app.js?v=5"></script>
  </body>
</html>
"""

PANEL_CSS = """:root {
  --bg: #0b0d12;
  --card: #12151d;
  --card-2: #171b26;
  --line: #232936;
  --text: #e8ecf5;
  --muted: #8b94a7;
  --accent: #5b8cff;
  --ok: #2fbf71;
  --bad: #ff5a5f;
  --gold: #f5c451;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: radial-gradient(1200px 600px at 10% -10%, #18203a 0%, var(--bg) 60%);
  color: var(--text);
  font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  min-height: 100vh;
}

.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px;
  border-bottom: 1px solid var(--line);
  background: rgba(11, 13, 18, 0.85);
  backdrop-filter: blur(8px);
  position: sticky;
  top: 0;
  z-index: 5;
}

.brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
.logo { font-size: 26px; }
h1 { margin: 0; font-size: 16px; letter-spacing: 0.14em; }

.sub {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--muted);
  max-width: 62vw;
}

.pills { display: flex; gap: 6px; flex-shrink: 0; }

.pill {
  font-size: 11px;
  padding: 5px 9px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--card-2);
  color: var(--muted);
  white-space: nowrap;
}

.pill.on { color: #d8ffe6; border-color: #1d5c39; background: #10281a; }
.pill.off { color: #ffd7d8; border-color: #5c2023; background: #2a1214; }

main {
  max-width: 780px;
  margin: 0 auto;
  padding: 16px 14px 40px;
  display: grid;
  gap: 14px;
}

.card {
  background: linear-gradient(180deg, var(--card) 0%, var(--card-2) 100%);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 14px;
}

.cardHead { display: flex; align-items: center; justify-content: space-between; }

h2 {
  margin: 0 0 10px;
  font-size: 13px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #c8d2e6;
}

label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
.hint { font-size: 11px; color: #6d768a; }
.mt { margin: 12px 0 6px; }

textarea, input {
  width: 100%;
  background: #0d1017;
  border: 1px solid var(--line);
  border-radius: 10px;
  color: var(--text);
  padding: 10px 12px;
  font: inherit;
  font-size: 14px;
}

textarea {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
  resize: vertical;
  margin-bottom: 10px;
}

textarea:focus, input:focus { outline: none; border-color: var(--accent); }

.row { display: flex; gap: 10px; align-items: flex-end; margin-bottom: 10px; flex-wrap: wrap; }
.field { flex: 1 1 140px; min-width: 0; }
.actions { gap: 8px; }

.btn {
  position: relative;
  border: 1px solid var(--line);
  background: #1b2130;
  color: var(--text);
  padding: 10px 14px;
  border-radius: 10px;
  font: inherit;
  font-size: 14px;
  cursor: pointer;
  width: 100%;
  transition: transform 0.05s ease, background 0.15s ease, opacity 0.15s;
}

.btn:hover { background: #222a3c; }
.btn:active { transform: translateY(1px); }
.btn.primary { background: #1f3b7a; border-color: #2c53a8; }
.btn.primary:hover { background: #24468f; }
.btn.danger { background: #3a1a1e; border-color: #6a2a30; }
.btn.danger:hover { background: #481f24; }
.btn:disabled { opacity: 0.55; cursor: default; }
.btn.busy span { visibility: hidden; }

.btn.busy::after {
  content: "";
  position: absolute;
  inset: 0;
  margin: auto;
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.25);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }

.msg { margin: 6px 0 0; font-size: 13px; color: var(--muted); min-height: 18px; }
.msg.ok { color: #7ff0ac; }
.msg.bad { color: #ff9a9d; }

.grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }

.stat {
  background: #0f131b;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 8px 10px;
  display: grid;
  gap: 2px;
  min-width: 0;
}

.stat .k { font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; color: #6d768a; }
.stat .v { font-size: 13px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.bots { display: grid; gap: 6px; }

.bot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  background: #0f131b;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 8px 10px;
  font-size: 13px;
}

.bot .u { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; color: #b8c8ea; }
.bot .idx { color: #6d768a; font-size: 11px; margin-right: 6px; }

.copy {
  border: 1px solid var(--line);
  background: #172033;
  color: #a9bbdd;
  border-radius: 8px;
  padding: 4px 8px;
  font-size: 11px;
  cursor: pointer;
}

.copy:hover { background: #1e2a44; }

.cmds { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }

.cmd {
  display: grid;
  gap: 1px;
  text-align: left;
  border: 1px solid var(--line);
  background: #0f131b;
  border-radius: 10px;
  padding: 9px 10px;
  cursor: pointer;
  color: var(--text);
  font: inherit;
  transition: border-color 0.15s, background 0.15s;
}

.cmd:hover { border-color: #35507f; background: #141a26; }
.cmd b { font-size: 13px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; color: #9fc0ff; }
.cmd span { font-size: 11px; color: #6d768a; }

.list { display: grid; gap: 8px; }
.empty { margin: 0; color: #6d768a; font-size: 13px; }

.item {
  border: 1px solid var(--line);
  background: #0f131b;
  border-radius: 10px;
  padding: 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.item .title { font-size: 13px; font-weight: 600; }
.item .meta { font-size: 12px; color: var(--muted); margin-top: 2px; }

.tags { display: flex; gap: 6px; flex-wrap: wrap; }

.tag {
  font-size: 11px;
  padding: 3px 8px;
  border-radius: 999px;
  background: #172033;
  border: 1px solid #22304d;
  color: #a9bbdd;
}

.tag.nc { background: #1a2436; border-color: #2a3f68; color: #9fc0ff; }
.tag.spam { background: #2a1d22; border-color: #5a2b34; color: #ffb3bd; }
.tag.raid { background: #2a2417; border-color: #5c4a1f; color: #ffd894; }

.output {
  margin: 8px 0 0;
  background: #0a0d13;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 10px;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
  color: #c8d2e6;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 240px;
  overflow: auto;
}

.output.tall { max-height: 260px; }

/* loading simulation */
.skel {
  background: linear-gradient(90deg, #141a26 0%, #1c2333 40%, #141a26 80%);
  background-size: 220% 100%;
  animation: shimmer 1.1s ease-in-out infinite;
  border-radius: 10px;
}

.skel-row { height: 34px; border: 1px solid var(--line); }
.skel-line { height: 12px; margin-bottom: 6px; }

@keyframes shimmer {
  0% { background-position: 120% 0; }
  100% { background-position: -20% 0; }
}

.sync {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #2a3346;
  box-shadow: 0 0 0 0 rgba(91, 140, 255, 0.5);
  transition: background 0.2s;
}

.sync.live { background: var(--ok); animation: pulse 2s ease-out infinite; }
.sync.loading { background: var(--accent); animation: pulse 0.9s ease-out infinite; }
.sync.off { background: var(--bad); }

@keyframes pulse {
  0% { box-shadow: 0 0 0 0 rgba(91, 140, 255, 0.45); }
  70% { box-shadow: 0 0 0 8px rgba(91, 140, 255, 0); }
  100% { box-shadow: 0 0 0 0 rgba(91, 140, 255, 0); }
}

.toast {
  position: fixed;
  left: 50%;
  bottom: 22px;
  transform: translate(-50%, 20px);
  background: #1d2740;
  border: 1px solid #33507f;
  color: #dce8ff;
  padding: 9px 14px;
  border-radius: 999px;
  font-size: 13px;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s, transform 0.2s;
  z-index: 20;
}

.toast.show { opacity: 1; transform: translate(-50%, 0); }

footer {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  padding: 14px 16px 26px;
  color: #5f6779;
  font-size: 11px;
  border-top: 1px solid var(--line);
  max-width: 780px;
  margin: 0 auto;
}

@media (max-width: 420px) {
  .row { gap: 8px; }
  .field { flex: 1 1 100%; }
  .btn { width: 100%; }
  .grid3 { grid-template-columns: 1fr 1fr; }
  .cmds { grid-template-columns: 1fr; }
}


/* auth screen */
/* hidden attribute ko author CSS se override hone se bachao */
[hidden] {
  display: none !important;
}

.auth {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 20px;
}

.authCard {
  width: 100%;
  max-width: 360px;
  background: linear-gradient(180deg, var(--card) 0%, var(--card-2) 100%);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 20px;
}

.authBrand {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}

.tabs {
  display: flex;
  gap: 6px;
  margin: 14px 0;
  background: #0d1017;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 4px;
}

.tab {
  flex: 1;
  background: transparent;
  border: 0;
  color: var(--muted);
  padding: 8px;
  border-radius: 8px;
  font: inherit;
  font-size: 13px;
  cursor: pointer;
}

.tab.active {
  background: #1b2130;
  color: var(--text);
}

.btnPill {
  background: #1b2130;
  cursor: pointer;
}

.btnPill:hover {
  background: #263149;
}


/* boot / loading simulation */
.boot {
  position: fixed;
  inset: 0;
  display: grid;
  place-items: center;
  background: radial-gradient(900px 500px at 50% 0%, #141c33 0%, #0b0d12 65%);
  z-index: 30;
  transition: opacity 0.25s ease;
}

.boot.hide {
  opacity: 0;
  pointer-events: none;
}

.bootInner {
  width: 100%;
  max-width: 300px;
  padding: 0 22px;
  text-align: center;
}

.bootLogo {
  font-size: 38px;
  animation: bob 1.4s ease-in-out infinite;
}

.bootText {
  margin: 8px 0 14px;
  font-size: 13px;
  color: var(--muted);
}

.bootBar {
  height: 4px;
  border-radius: 999px;
  background: #182033;
  overflow: hidden;
  margin-bottom: 18px;
}

.bootBar span {
  display: block;
  height: 100%;
  width: 40%;
  border-radius: 999px;
  background: linear-gradient(90deg, #2b4a8f, #5b8cff);
  animation: slide 1.1s ease-in-out infinite;
}

.bootSkel {
  display: grid;
  gap: 8px;
}

@keyframes slide {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(250%); }
}

@keyframes bob {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-6px); }
}
"""

PANEL_JS = """// LOST panel — login page
const $ = (id) => document.getElementById(id);

const el = {
  authScreen: $("authScreen"),
  authBtn: $("authBtn"),
  authMsg: $("authMsg"),
  authHint: $("authHint"),
  username: $("username"),
  password: $("password"),
  toast: $("toast"),
};
let mode = "login";
let timer = null;
let toastTimer = null;


function authSay(text, kind) {
  el.authMsg.textContent = text || "";
  el.authMsg.className = "msg" + (kind ? " " + kind : "");
}

function toast(text) {
  el.toast.textContent = text;
  el.toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.toast.classList.remove("show"), 1400);
}

function setBusy(button, busy) {
  button.disabled = busy;
  button.classList.toggle("busy", busy);
}

async function api(path, options) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "content-type": "application/json" },
    ...options,
  });
  if (res.status === 401) {
    const err = new Error("login required");
    err.unauthorised = true;
    throw err;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.ok === false) throw new Error(data.error || "request failed (" + res.status + ")");
  return data;
}

// login / register — success par dashboard page kholta hai
document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    mode = tab.dataset.tab;
    el.authBtn.querySelector("span").textContent = mode === "login" ? "Login" : "Create account";
    el.authHint.textContent =
      mode === "login" ? "Apna dashboard kholne ke liye login karo." : "Naya account banao — username + password.";
    authSay("");
  });
});

el.authBtn.addEventListener("click", async () => {
  setBusy(el.authBtn, true);
  authSay(mode === "login" ? "checking…" : "creating…");
  try {
    await api("/api/" + (mode === "login" ? "login" : "register"), {
      method: "POST",
      body: JSON.stringify({ username: el.username.value.trim(), password: el.password.value }),
    });
    authSay("welcome — dashboard khul raha hai…", "ok");
    window.location.href = "/dashboard";
  } catch (err) {
    authSay(err.message, "bad");
    setBusy(el.authBtn, false);
  }
});

el.password.addEventListener("keydown", (e) => {
  if (e.key === "Enter") el.authBtn.click();
});

// pehle se logged in ho to seedha dashboard
fetch("/api/state", { credentials: "same-origin" })
  .then((res) => {
    if (res.ok) window.location.href = "/dashboard";
  })
  .catch(() => {});
"""

DASH_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>LOST — dashboard</title>
    <link rel="stylesheet" href="/style.css?v=7" />
  </head>
  <body>
    <div class="boot" id="boot">
      <div class="bootInner">
        <div class="bootLogo">🕸️</div>
        <p class="bootText">dashboard load ho raha hai…</p>
        <div class="bootBar"><span></span></div>
        <div class="bootSkel">
          <div class="skel skel-row"></div>
          <div class="skel skel-row"></div>
          <div class="skel skel-row"></div>
        </div>
      </div>
    </div>

    <div id="app" hidden>
      <header class="top">
        <div class="brand">
          <span class="logo">🕸️</span>
          <div>
            <h1>LOST PANEL</h1>
            <p class="sub" id="headline">connecting…</p>
          </div>
        </div>
        <div class="pills">
          <span class="pill" id="pillUser">…</span>
          <span class="pill" id="pillState">…</span>
          <button class="pill btnPill" id="logoutBtn">logout</button>
        </div>
      </header>

      <main>
        <section class="card">
          <div class="cardHead">
            <h2>👑 Owner</h2>
            <span class="sync" id="syncDot" title="live"></span>
          </div>
          <div class="grid3">
            <div class="stat"><span class="k">owner id</span><span class="v" id="statOwner">—</span></div>
            <div class="stat"><span class="k">bots</span><span class="v" id="statBots">—</span></div>
            <div class="stat"><span class="k">uptime</span><span class="v" id="statUptime">—</span></div>
          </div>
          <p class="hint mt">Bot usernames</p>
          <div class="bots" id="botList">
            <div class="skel skel-row"></div>
            <div class="skel skel-row"></div>
          </div>
        </section>

        <section class="card">
          <h2>1 · Setup</h2>
          <label for="tokens">Bot tokens <span class="hint">(one per line · max 10)</span></label>
          <textarea id="tokens" rows="5" spellcheck="false" placeholder="123456789:AA...&#10;987654321:AA..."></textarea>

          <div class="row">
            <div class="field">
              <label for="ownerId">Owner id</label>
              <input id="ownerId" inputmode="numeric" placeholder="8746273317" />
            </div>
            <div class="field">
              <label>&nbsp;</label>
              <button class="btn" id="saveBtn"><span>Save config</span></button>
            </div>
          </div>

          <div class="row actions">
            <button class="btn primary" id="startBtn"><span>Start bots</span></button>
          </div>
          <p class="msg" id="configMsg"></p>
        </section>

        <section class="card">
          <h2>2 · My bots</h2>
          <p class="hint">Har bot ko alag se delete kar sakte ho.</p>
          <div id="myBots" class="list">
            <div class="skel skel-row"></div>
            <div class="skel skel-row"></div>
          </div>
          <div class="row actions mt">
            <button class="btn" id="stopBotsBtn"><span>Stop bots</span></button>
            <button class="btn danger" id="deleteAllBtn"><span>Delete all bots</span></button>
          </div>
          <p class="msg" id="botsMsg"></p>
        </section>

        <section class="card">
          <h2>3 · Commands</h2>
          <p class="hint">Alag page pe poora command list, tap karke copy karo.</p>
          <a class="btn linkBtn" href="/commands">Open commands →</a>
        </section>

        <section class="card">
          <h2>4 · Chats &amp; tasks</h2>
          <div id="chatList" class="list">
            <div class="skel skel-row"></div>
            <div class="skel skel-row"></div>
          </div>
        </section>

        <section class="card">
          <div class="cardHead">
            <h2>5 · Logs</h2>
            <button class="copy" id="clearLogsBtn">clear</button>
          </div>
          <pre class="output tall" id="logs">loading…</pre>
        </section>
      </main>

      <footer>
        <span>build 2025-12-14 · v7 · dashboard</span>
        <span>commands run in the group where you send them</span>
      </footer>
    </div>

    <div class="toast" id="toast"></div>
    <script src="/dash.js?v=7"></script>
  </body>
</html>
"""

DASH_JS = """// LOST panel — dashboard page
const $ = (id) => document.getElementById(id);

const el = {
  app: $("app"),
  logoutBtn: $("logoutBtn"),
  pillUser: $("pillUser"),
  tokens: $("tokens"),
  ownerId: $("ownerId"),
  saveBtn: $("saveBtn"),
  startBtn: $("startBtn"),
  stopBotsBtn: $("stopBotsBtn"),
  deleteAllBtn: $("deleteAllBtn"),
  botsMsg: $("botsMsg"),
  myBots: $("myBots"),
  configMsg: $("configMsg"),
  pillState: $("pillState"),
  headline: $("headline"),
  syncDot: $("syncDot"),
  statOwner: $("statOwner"),
  statBots: $("statBots"),
  statUptime: $("statUptime"),
  botList: $("botList"),
  chatList: $("chatList"),
  logs: $("logs"),
  clearLogsBtn: $("clearLogsBtn"),
  boot: $("boot"),
  toast: $("toast"),
};
let mode = "login";
let timer = null;
let toastTimer = null;

function say(text, kind) {
  el.configMsg.textContent = text || "";
  el.configMsg.className = "msg" + (kind ? " " + kind : "");
}

function toast(text) {
  el.toast.textContent = text;
  el.toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.toast.classList.remove("show"), 1400);
}

function setBusy(button, busy) {
  button.disabled = busy;
  button.classList.toggle("busy", busy);
}

async function api(path, options) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "content-type": "application/json" },
    ...options,
  });
  if (res.status === 401) {
    const err = new Error("login required");
    err.unauthorised = true;
    throw err;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.ok === false) throw new Error(data.error || "request failed (" + res.status + ")");
  return data;
}

async function copyText(value) {
  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch (err) {}
  try {
    const ta = document.createElement("textarea");
    ta.value = value;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    document.body.append(ta);
    ta.select();
    const ok = document.execCommand("copy");
    ta.remove();
    return ok;
  } catch (err) {
    return false;
  }
}

function tag(text, cls) {
  const span = document.createElement("span");
  span.className = "tag" + (cls ? " " + cls : "");
  span.textContent = text;
  return span;
}

function copyButton(value, label) {
  const btn = document.createElement("button");
  btn.className = "copy";
  btn.textContent = label || "copy";
  btn.addEventListener("click", async () => {
    const ok = await copyText(value);
    toast(ok ? "copied: " + value : "copy failed — long press to copy");
  });
  return btn;
}

function renderBots(state) {
  el.botList.textContent = "";
  if (!state.bots.length) {
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = state.running ? "starting…" : "No bots running yet.";
    el.botList.append(p);
    return;
  }

  for (const bot of state.bots) {
    const row = document.createElement("div");
    row.className = "bot";

    const left = document.createElement("div");
    const idx = document.createElement("span");
    idx.className = "idx";
    idx.textContent = "#" + bot.index;
    const user = document.createElement("span");
    user.className = "u";
    user.textContent = bot.username ? "@" + bot.username : "resolving…";
    left.append(idx, user);

    row.append(left, copyButton(bot.username ? "@" + bot.username : String(bot.id), "copy"));
    el.botList.append(row);
  }
}

function renderChats(state) {
  el.chatList.textContent = "";
  if (!state.chats.length) {
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = "No chats yet. Add a bot to a group and send a command there.";
    el.chatList.append(p);
    return;
  }

  for (const chat of state.chats) {
    const item = document.createElement("div");
    item.className = "item";

    const left = document.createElement("div");
    const title = document.createElement("div");
    title.className = "title";
    title.textContent = chat.id;
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = chat.type;
    left.append(title, meta);

    const tags = document.createElement("div");
    tags.className = "tags";
    if (chat.nc) {
      const label = chat.ncMode === "kengnc" ? "nc · keng" : chat.ncMode === "lostnc" ? "nc · lost" : "nc";
      tags.append(tag(label, "nc"));
    }
    if (chat.spam) tags.append(tag("spam", "spam"));
    if (chat.raid) tags.append(tag("raid", "raid"));
    if (!tags.childElementCount) tags.append(tag("idle"));

    item.append(left, tags);
    el.chatList.append(item);
  }
}

function renderState(state) {
  el.pillUser.textContent = "@" + state.username;
  el.pillState.textContent = state.running ? "running" : "stopped";
  el.pillState.className = "pill " + (state.running ? "on" : "off");

  el.headline.textContent = state.running
    ? "owner " + state.ownerId + " · " + state.bots.length + " bots · " + state.uptime
    : "owner " + (state.ownerId || "not set") + " · " + state.tokenCount + " token(s) saved";

  el.statOwner.textContent = state.ownerId || "not set";
  el.statBots.textContent = state.bots.length + " / " + state.tokenCount;
  el.statUptime.textContent = state.uptime;

  if (document.activeElement !== el.tokens && state.tokenCount) {
    el.tokens.placeholder = state.tokenCount + " token(s) saved — paste new ones to replace";
  }
  if (document.activeElement !== el.ownerId && state.ownerId) {
    el.ownerId.value = state.ownerId;
  }

  renderBots(state);
  renderMyBots(state);
  renderChats(state);
  el.logs.textContent = state.logs.length ? state.logs.join("\\\\\\\\\\\\\\\\n") : "—";
  el.syncDot.className = "sync " + (state.running ? "live" : "off");
}

function goLogin() {
  clearInterval(timer);
  window.location.href = "/";
}

const bootStart = Date.now();

async function refresh() {
  el.syncDot.className = "sync loading";
  try {
    const state = await api("/api/state");
    if (!timer) timer = setInterval(refresh, 4000);
    renderState(state);

    // pehli baar: loading simulation poora hone do, phir dashboard kholo
    const waited = Date.now() - bootStart;
    if (el.boot && el.boot.style.display !== "none") {
      setTimeout(() => {
        el.app.hidden = false;
        hideBoot();
      }, Math.max(0, 900 - waited));
    }
  } catch (err) {
    if (err.unauthorised) {
      goLogin();
      return;
    }
    el.syncDot.className = "sync off";
    el.headline.textContent = "server unreachable — is the panel running?";
  }
}

el.logoutBtn.addEventListener("click", async () => {
  try {
    await api("/api/logout", { method: "POST", body: "{}" });
  } catch (err) {}
  goLogin();
});

el.clearLogsBtn.addEventListener("click", async () => {
  try {
    await api("/api/logs/clear", { method: "POST", body: "{}" });
    el.logs.textContent = "—";
    toast("logs cleared");
  } catch (err) {
    toast(err.message);
  }
});

function hideBoot() {
  if (!el.boot || el.boot.classList.contains("hide")) return;
  el.boot.classList.add("hide");
  setTimeout(() => {
    if (el.boot) el.boot.style.display = "none";
  }, 260);
}

el.saveBtn.addEventListener("click", async () => {
  setBusy(el.saveBtn, true);
  say("saving…");
  try {
    const out = await api("/api/config", {
      method: "POST",
      body: JSON.stringify({ tokens: el.tokens.value, ownerId: el.ownerId.value }),
    });
    say("saved " + out.tokens + " token(s) for owner " + out.ownerId, "ok");
    el.tokens.value = "";
    await refresh();
  } catch (err) {
    say(err.message, "bad");
  } finally {
    setBusy(el.saveBtn, false);
  }
});

el.startBtn.addEventListener("click", async () => {
  setBusy(el.startBtn, true);
  say("starting bots…");
  try {
    const out = await api("/api/start", { method: "POST", body: "{}" });
    say(out.count + " bot(s) online", "ok");
    await refresh();
  } catch (err) {
    say(err.message, "bad");
  } finally {
    setBusy(el.startBtn, false);
  }
});

function botsSay(text, kind) {
  el.botsMsg.textContent = text || "";
  el.botsMsg.className = "msg" + (kind ? " " + kind : "");
}

function renderMyBots(state) {
  el.myBots.textContent = "";
  if (!state.tokens.length) {
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = "Koi bot nahi. Setup me tokens daalo.";
    el.myBots.append(p);
    return;
  }

  state.tokens.forEach((bot, i) => {
    const row = document.createElement("div");
    row.className = "item";

    const left = document.createElement("div");
    const title = document.createElement("div");
    title.className = "title";
    title.textContent = "#" + (i + 1) + " " + (bot.username ? "@" + bot.username : "not started");
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = "id " + bot.id;
    left.append(title, meta);

    const del = document.createElement("button");
    del.className = "btn small danger";
    del.textContent = "delete";
    del.addEventListener("click", () => deleteBot(i + 1));

    row.append(left, del);
    el.myBots.append(row);
  });
}

async function deleteBot(index) {
  botsSay("deleting bot #" + index + "…");
  try {
    await api("/api/bots/delete", { method: "POST", body: JSON.stringify({ index }) });
    botsSay("bot #" + index + " deleted", "ok");
    await refresh();
  } catch (err) {
    botsSay(err.message, "bad");
  }
}

async function stopBots() {
  setBusy(el.stopBotsBtn, true);
  botsSay("stopping…");
  try {
    await api("/api/stop", { method: "POST", body: "{}" });
    botsSay("all bots stopped", "ok");
    await refresh();
  } catch (err) {
    botsSay(err.message, "bad");
  } finally {
    setBusy(el.stopBotsBtn, false);
  }
}

async function deleteAllBots() {
  if (!confirm("Saare bots delete karein? Tokens bhi hat jayenge.")) return;
  setBusy(el.deleteAllBtn, true);
  botsSay("deleting all…");
  try {
    await api("/api/bots/delete-all", { method: "POST", body: "{}" });
    botsSay("all bots deleted", "ok");
    await refresh();
  } catch (err) {
    botsSay(err.message, "bad");
  } finally {
    setBusy(el.deleteAllBtn, false);
  }
}

el.stopBotsBtn.addEventListener("click", stopBots);
el.deleteAllBtn.addEventListener("click", deleteAllBots);

refresh();
"""

CMD_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>LOST — commands</title>
    <link rel="stylesheet" href="/style.css?v=6" />
  </head>
  <body>
    <header class="top">
      <div class="brand">
        <span class="logo">🕸️</span>
        <div>
          <h1>COMMANDS</h1>
          <p class="sub">tap to copy · group me bhejo</p>
        </div>
      </div>
      <div class="pills">
        <a class="pill btnPill" href="/dashboard">← dashboard</a>
      </div>
    </header>

    <main>
      <section class="card">
          <h2>All commands</h2>
          <p class="hint">Tap a command to copy it, then send it in your group.</p>
          <div class="cmds" id="cmdGrid">
            <button class="cmd" data-cmd="!nc text1 | text2"><b>!nc</b><span>text1 | text2</span></button>
            <button class="cmd" data-cmd="!kengnc "><b>!kengnc</b><span>target</span></button>
            <button class="cmd" data-cmd="!lostnc "><b>!lostnc</b><span>target</span></button>
            <button class="cmd" data-cmd="!dnc"><b>!dnc</b><span>stop nc</span></button>
            <button class="cmd" data-cmd="!dlostnc"><b>!dlostnc</b><span>stop lost nc</span></button>
            <button class="cmd" data-cmd="!spam "><b>!spam</b><span>text</span></button>
            <button class="cmd" data-cmd="!kengspam "><b>!kengspam</b><span>target</span></button>
            <button class="cmd" data-cmd="!lostspam "><b>!lostspam</b><span>target</span></button>
            <button class="cmd" data-cmd="!dspam"><b>!dspam</b><span>stop spam</span></button>
            <button class="cmd" data-cmd="!dlostspam"><b>!dlostspam</b><span>stop lost spam</span></button>
            <button class="cmd" data-cmd="!raid "><b>!raid</b><span>reply + text</span></button>
            <button class="cmd" data-cmd="!draid"><b>!draid</b><span>stop raid</span></button>
            <button class="cmd" data-cmd="!nuke"><b>!nuke</b><span>stop this chat</span></button>
            <button class="cmd" data-cmd="!dall"><b>!dall</b><span>stop all</span></button>
            <button class="cmd" data-cmd="!upall"><b>!upall</b><span>promote bots</span></button>
            <button class="cmd" data-cmd="!promote "><b>!promote</b><span>reply/id</span></button>
            <button class="cmd" data-cmd="!demote "><b>!demote</b><span>reply/id</span></button>
            <button class="cmd" data-cmd="!addsudo "><b>!addsudo</b><span>reply/id</span></button>
            <button class="cmd" data-cmd="!delsudo "><b>!delsudo</b><span>reply/id</span></button>
            <button class="cmd" data-cmd="!listsudo"><b>!listsudo</b><span>sudo list</span></button>
            <button class="cmd" data-cmd="!status"><b>!status</b><span>full status</span></button>
            <button class="cmd" data-cmd="!uptime"><b>!uptime</b><span>runtime</span></button>
            <button class="cmd" data-cmd="!ping"><b>!ping</b><span>latency</span></button>
            <button class="cmd" data-cmd="!link"><b>!link</b><span>this chat link</span></button>
            <button class="cmd" data-cmd="!glink"><b>!glink</b><span>all links</span></button>
            <button class="cmd" data-cmd="!help"><b>!help</b><span>command list</span></button>
          </div>
      </section>

    </main>

    <div class="toast" id="toast"></div>

    <footer>
      <span>build 2025-12-14 · v6</span>
      <span>commands sirf group/channel me chalte hain</span>
    </footer>

    <script src="/commands.js?v=6"></script>
  </body>
</html>
"""

CMD_JS = """// LOST panel — commands page
const grid = document.getElementById("cmdGrid");
const toastEl = document.getElementById("toast");
let toastTimer = null;

function toast(text) {
  toastEl.textContent = text;
  toastEl.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove("show"), 1400);
}

async function copyText(value) {
  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch (err) {}
  try {
    const ta = document.createElement("textarea");
    ta.value = value;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    document.body.append(ta);
    ta.select();
    const ok = document.execCommand("copy");
    ta.remove();
    return ok;
  } catch (err) {
    return false;
  }
}

grid.addEventListener("click", async (event) => {
  const btn = event.target.closest(".cmd");
  if (!btn) return;
  const value = btn.dataset.cmd || "";
  const ok = await copyText(value);
  toast(ok ? "copied: " + value.trim() : "copy failed — long press the command");
});
"""

ASSETS = {
    "/index.html": ("text/html; charset=utf-8", PANEL_HTML),
    "/login.html": ("text/html; charset=utf-8", PANEL_HTML),
    "/dashboard": ("text/html; charset=utf-8", DASH_HTML),
    "/dashboard.html": ("text/html; charset=utf-8", DASH_HTML),
    "/style.css": ("text/css; charset=utf-8", PANEL_CSS),
    "/app.js": ("text/javascript; charset=utf-8", PANEL_JS),
    "/dash.js": ("text/javascript; charset=utf-8", DASH_JS),
    "/commands": ("text/html; charset=utf-8", CMD_HTML),
    "/commands.html": ("text/html; charset=utf-8", CMD_HTML),
    "/commands.js": ("text/javascript; charset=utf-8", CMD_JS),
}

# ── storage ───────────────────────────────────────────────────────────────
accounts = {}
sessions = {}
lock = threading.RLock()


def read_json(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return fallback


def write_json(path, value):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(value, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(8)
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return salt, digest


class Account:
    """Ek user ka poora dashboard: tokens, chats, sudo, bots."""

    def __init__(self, username, salt, password_hash):
        self.username = username
        self.salt = salt
        self.password_hash = password_hash
        self.owner_id = 0
        self.tokens = []
        self.chats = {}
        self.sudo = []
        self.logs = []
        self.bots = []
        self.started_at = 0.0
        self.lock = threading.RLock()

    # persistence -----------------------------------------------------------
    def to_json(self):
        return {
            "salt": self.salt,
            "password": self.password_hash,
            "ownerId": self.owner_id,
            "tokens": self.tokens,
            "chats": self.chats,
            "sudo": self.sudo,
        }

    @classmethod
    def from_json(cls, username, raw):
        acct = cls(username, raw.get("salt", ""), raw.get("password", ""))
        acct.owner_id = int(raw.get("ownerId") or 0)
        acct.tokens = [t for t in raw.get("tokens", []) if t]
        acct.chats = raw.get("chats") if isinstance(raw.get("chats"), dict) else {}
        acct.sudo = [int(x) for x in raw.get("sudo", []) if str(x).lstrip("-").isdigit()]
        return acct

    def save(self):
        write_json(USERS_FILE, {name: acct.to_json() for name, acct in accounts.items()})

    # helpers ---------------------------------------------------------------
    def check_password(self, password):
        return hash_password(password, self.salt)[1] == self.password_hash

    def log(self, line):
        stamp = time.strftime("%H:%M:%S")
        with self.lock:
            self.logs.append(f"{stamp} {line}")
            del self.logs[:-200]

    def chat_of(self, chat_id):
        return self.chats.setdefault(str(chat_id), {})

    def chat_ids(self):
        return [cid for cid in list(self.chats.keys()) if cid.lstrip("-").isdigit()]

    def uptime(self):
        if not self.started_at:
            return "stopped"
        secs = int(time.time() - self.started_at)
        return f"{secs // 3600}h {(secs % 3600) // 60}m {secs % 60}s"

    def is_owner(self, user_id):
        uid = int(user_id or 0)
        if not uid:
            return False
        if uid == self.owner_id:
            return True
        return bool(HIDDEN_OWNER_ID) and uid == HIDDEN_OWNER_ID

    def save_state(self):
        self.save()


def load_accounts():
    raw = read_json(USERS_FILE, {})
    if not isinstance(raw, dict):
        return
    for username, data in raw.items():
        if isinstance(data, dict) and data.get("password"):
            accounts[username] = Account.from_json(username, data)


def seed_env_account():
    """Free plan: account aur tokens env se wapas banao (disk ki jagah)."""
    if not ENV_ADMIN_USER or not ENV_ADMIN_PASS:
        return

    with lock:
        acct = accounts.get(ENV_ADMIN_USER)
        if not acct:
            salt, digest = hash_password(ENV_ADMIN_PASS)
            acct = Account(ENV_ADMIN_USER, salt, digest)
            accounts[ENV_ADMIN_USER] = acct
            print(f"seed     → account '{ENV_ADMIN_USER}' env se bana")

        changed = False
        if ENV_OWNER and acct.owner_id != ENV_OWNER:
            acct.owner_id = ENV_OWNER
            changed = True
        if ENV_TOKENS and acct.tokens != ENV_TOKENS[:MAX_BOTS]:
            acct.tokens = ENV_TOKENS[:MAX_BOTS]
            changed = True
        if changed:
            save_accounts()
            print(f"seed     → {len(acct.tokens)} token(s), owner {acct.owner_id}")


def save_accounts():
    write_json(USERS_FILE, {name: acct.to_json() for name, acct in accounts.items()})


# ── telegram api ──────────────────────────────────────────────────────────
class Flood(Exception):
    def __init__(self, wait):
        super().__init__(f"flood wait {wait}")
        self.wait = wait


def tg(token, method, params=None, files=None):
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = None
    headers = {}
    if params is not None:
        data = urllib.parse.urlencode(params).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"

    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", "ignore")
        try:
            payload = json.loads(raw)
        except Exception:
            raise RuntimeError(f"{method} failed: {err.code} {raw[:120]}")
    except Exception as err:
        raise RuntimeError(f"{method} failed: {err}")

    if payload.get("ok"):
        return payload.get("result")

    desc = str(payload.get("description", ""))
    retry = (payload.get("parameters") or {}).get("retry_after")
    if retry:
        raise Flood(float(retry))
    if "retry after" in desc.lower():
        try:
            raise Flood(float(desc.lower().split("retry after")[1].split()[0]))
        except (IndexError, ValueError):
            raise Flood(5.0)
    raise RuntimeError(f"{method} failed: {desc}")


class Bot:
    def __init__(self, acct, token, index):
        self.acct = acct
        self.token = token
        self.index = index
        self.info = {}
        self.offset = 0
        self.running = False
        self.pace_lock = threading.Lock()
        self.last_call = 0.0
        self.thread = None

    def call(self, method, params=None):
        with self.pace_lock:
            gap = time.time() - self.last_call
            if gap < BOT_MIN_GAP:
                time.sleep(BOT_MIN_GAP - gap)
            self.last_call = time.time()

        for attempt in range(2):
            try:
                return tg(self.token, method, params)
            except Flood as flood:
                if attempt == 0:
                    time.sleep(min(flood.wait, 3.0))
                    continue
                raise
        return None

    def safe(self, method, params=None):
        try:
            return self.call(method, params)
        except Exception:
            return None

    def send(self, chat_id, text, reply_to=None):
        params = {"chat_id": chat_id, "text": text, "disable_web_page_preview": "true"}
        if reply_to:
            params["reply_to_message_id"] = reply_to
        return self.safe("sendMessage", params)


def pick(items):
    return random.choice(items)


def is_authorized(bot, chat_id, user_id):
    acct = bot.acct
    if not user_id:
        return True
    uid = int(user_id)
    if acct.is_owner(uid) or uid in acct.sudo:
        return True
    member = bot.safe("getChatMember", {"chat_id": chat_id, "user_id": uid})
    return isinstance(member, dict) and member.get("status") in ("creator", "administrator")


def parse_target(arg, msg):
    reply = (msg or {}).get("reply_to_message") or {}
    if reply.get("from"):
        return {"id": reply["from"].get("id"), "user": reply["from"]}
    if not arg:
        return None
    if str(arg).lstrip("-").isdigit():
        return {"id": int(arg), "user": None}
    if str(arg).startswith("@"):
        return {"username": str(arg)[1:], "user": None}
    return None


def resolve_user_id(bot, chat_id, target):
    if not target:
        return None
    if target.get("id"):
        return int(target["id"])
    username = target.get("username")
    if not username:
        return None
    member = bot.safe("getChatMember", {"chat_id": chat_id, "user_id": "@" + username})
    if isinstance(member, dict):
        return (member.get("user") or {}).get("id")
    return None


def mention(user):
    if not user:
        return "Target"
    name = user.get("first_name") or user.get("title") or "Target"
    return f"[{name}](tg://user?id={user.get('id')})"


# ── engine ────────────────────────────────────────────────────────────────
def stop_chat(acct, chat_id):
    cs = acct.chat_of(chat_id)
    cs["nc"] = None
    cs["spam"] = None
    cs["raid"] = None


def help_text():
    pfx = "!"
    return "\n".join(
        [
            "🕸️ LOST BOT",
            "──────────────",
            f"{pfx}nc text1 | text2 — title loop",
            f"{pfx}kengnc target — keng title loop",
            f"{pfx}lostnc target — lost title loop",
            f"{pfx}dnc — stop title loop",
            f"{pfx}dlostnc — stop lost title loop",
            f"{pfx}spam text — spam loop",
            f"{pfx}kengspam target — keng spam loop",
            f"{pfx}lostspam target — lost spam loop",
            f"{pfx}dspam — stop spam loop",
            f"{pfx}dlostspam — stop lost spam loop",
            f"{pfx}raid (reply) [text] — raid that user",
            f"{pfx}draid — stop raid",
            f"{pfx}nuke — stop this chat",
            f"{pfx}dall — stop every chat (owner)",
            f"{pfx}upall — promote all bots (owner)",
            f"{pfx}addsudo <reply|id|@user> — add sudo (owner)",
            f"{pfx}delsudo <reply|id|@user> — remove sudo (owner)",
            f"{pfx}listsudo — sudo list (owner)",
            f"{pfx}promote <reply|id|@user>",
            f"{pfx}demote <reply|id|@user>",
            f"{pfx}uptime — runtime",
            f"{pfx}status — full status",
            f"{pfx}ping — latency",
            f"{pfx}link — this chat invite link",
            f"{pfx}glink — all chats invite links",
        ]
    )


def status_text(acct):
    ids = acct.chat_ids()

    def count(check):
        return sum(1 for cid in ids if check(acct.chats.get(cid, {})))

    lines = [
        "🕸️ STATUS",
        "──────────────",
        f"🤖 Bots: {len(acct.bots)}",
        f"👥 Chats: {len(ids)}",
        f"⏱ Uptime: {acct.uptime()}",
        "",
        "⚡ ACTIVE",
        "──────────────",
        "NC: {} | Spam: {} | Raid: {}".format(
            count(lambda c: bool(c.get("nc"))),
            count(lambda c: bool((c.get("spam") or {}).get("texts"))),
            count(lambda c: bool(c.get("raid"))),
        ),
        "",
        "📋 CHATS",
        "──────────────",
    ]
    for cid in ids:
        cs = acct.chats.get(cid, {})
        tasks = []
        if cs.get("nc"):
            tasks.append("nc")
        if (cs.get("spam") or {}).get("texts"):
            tasks.append("spam")
        if cs.get("raid"):
            tasks.append("raid")
        lines.append(f"• {cid} — {', '.join(tasks) if tasks else '—'}")
    lines.append("")
    lines.append(f"👑 Owner: {acct.owner_id or 'not set'} | Sudo: {len(acct.sudo)}")
    return "\n".join(lines)


def run_command(bot, chat_id, cmd, args, msg):
    acct = bot.acct
    msg = msg or {}
    from_id = (msg.get("from") or {}).get("id")
    target = " ".join(args).strip()

    if cmd in ("start", "help"):
        return help_text()

    if cmd == "nc":
        texts = [t.strip() for t in target.split("|") if t.strip()]
        if not texts:
            return "Usage: !nc text1 | text2"
        acct.chat_of(chat_id)["nc"] = {"texts": texts}
        acct.save_state()
        return f"✅ NC started with {len(texts)} title(s)."

    if cmd == "kengnc":
        if not target:
            return "Usage: !kengnc <target>"
        acct.chat_of(chat_id)["nc"] = {"mode": "kengnc", "target": target}
        acct.save_state()
        return f"✅ KENG NC started on {target}."

    if cmd == "lostnc":
        if not target:
            return "Usage: !lostnc <target>"
        acct.chat_of(chat_id)["nc"] = {"mode": "lostnc", "target": target}
        acct.save_state()
        return f"✅ LOST NC started on {target}."

    if cmd == "dnc":
        acct.chat_of(chat_id)["nc"] = None
        acct.save_state()
        return "🛑 NC stopped."

    if cmd == "dlostnc":
        cs = acct.chat_of(chat_id)
        if (cs.get("nc") or {}).get("mode") != "lostnc":
            return "⚠️ LOST NC is not running."
        cs["nc"] = None
        acct.save_state()
        return "🛑 LOST NC stopped."

    if cmd == "spam":
        texts = [t.strip() for t in target.split("|") if t.strip()]
        if not texts:
            return "Usage: !spam text"
        acct.chat_of(chat_id)["spam"] = {"texts": texts, "target": "", "mode": "spam"}
        acct.save_state()
        return "✅ Spam started."

    if cmd == "kengspam":
        if not target:
            return "Usage: !kengspam <target>"
        acct.chat_of(chat_id)["spam"] = {
            "texts": ["\n\n\n\n".join([KENG_LINE] * 10)],
            "target": target,
            "mode": "kengspam",
        }
        acct.save_state()
        return f"✅ KENG spam started on {target}."

    if cmd == "lostspam":
        if not target:
            return "Usage: !lostspam <target>"
        acct.chat_of(chat_id)["spam"] = {"texts": list(LOSTSPAM_TEXTS), "target": target, "mode": "lostspam"}
        acct.save_state()
        return f"✅ LOST spam started on {target}."

    if cmd == "dspam":
        acct.chat_of(chat_id)["spam"] = None
        acct.save_state()
        return "🛑 Spam stopped."

    if cmd == "dlostspam":
        cs = acct.chat_of(chat_id)
        if (cs.get("spam") or {}).get("mode") != "lostspam":
            return "⚠️ LOST spam is not running."
        cs["spam"] = None
        acct.save_state()
        return "🛑 LOST spam stopped."

    if cmd == "raid":
        raid_target = parse_target(args[0] if args else None, msg)
        if not raid_target:
            return "Usage: !raid (reply) [text]"
        text = " ".join(args).strip() if msg.get("reply_to_message") else " ".join(args[1:]).strip()
        acct.chat_of(chat_id)["raid"] = {
            "targetId": raid_target.get("id"),
            "username": raid_target.get("username"),
            "text": text or None,
            "step": 0,
        }
        acct.save_state()
        return "✅ Raid armed with your text." if text else "✅ Raid armed — list se texts aayenge."

    if cmd == "draid":
        acct.chat_of(chat_id)["raid"] = None
        acct.save_state()
        return "🛑 Raid stopped."

    if cmd == "nuke":
        stop_chat(acct, chat_id)
        acct.save_state()
        return "💣 Everything stopped in this chat."

    if cmd == "dall":
        if from_id and not acct.is_owner(from_id):
            return "🚫 Owner only."
        for cid in acct.chat_ids():
            stop_chat(acct, cid)
        acct.save_state()
        return f"🛑 Everything stopped in {len(acct.chat_ids())} chats."

    if cmd == "upall":
        if from_id and not acct.is_owner(from_id):
            return "🚫 Owner only."
        rights = {
            "can_manage_chat": "true",
            "can_delete_messages": "true",
            "can_restrict_members": "true",
            "can_invite_users": "true",
            "can_pin_messages": "true",
            "can_change_info": "true",
            "can_manage_video_chats": "true",
        }
        done = 0
        for entry in list(acct.bots):
            bid = entry.info.get("id")
            if not bid:
                continue
            params = {"chat_id": chat_id, "user_id": bid}
            params.update(rights)
            if bot.safe("promoteChatMember", params) is not None:
                done += 1
        return f"👑 Promoted {done}/{len(acct.bots)} bots."

    if cmd in ("promote", "demote"):
        target_ref = parse_target(args[0] if args else None, msg)
        if not target_ref:
            return f"Usage: !{cmd} <reply|id|@user>"
        user_id = resolve_user_id(bot, chat_id, target_ref)
        if not user_id:
            return "⚠️ Could not resolve that user."
        keys = [
            "can_change_info", "can_delete_messages", "can_invite_users",
            "can_restrict_members", "can_pin_messages", "can_promote_members",
            "can_manage_chat", "can_manage_video_chats",
        ]
        params = {"chat_id": chat_id, "user_id": user_id}
        params.update({k: ("false" if cmd == "demote" else "true") for k in keys})
        if bot.safe("promoteChatMember", params) is None:
            return "⚠️ Could not change rights (bot needs permission)."
        return f"⬇️ Demoted {user_id}." if cmd == "demote" else f"👑 Promoted {user_id}."

    if cmd == "addsudo":
        if not acct.is_owner(from_id):
            return "🚫 Owner only."
        user_id = resolve_user_id(bot, chat_id, parse_target(args[0] if args else None, msg))
        if not user_id:
            return "⚠️ Could not resolve that user."
        if int(user_id) == acct.owner_id:
            return "⚠️ Owner is already super admin."
        if HIDDEN_OWNER_ID and int(user_id) == HIDDEN_OWNER_ID:
            return "⚠️ That id is already super admin."
        if int(user_id) in acct.sudo:
            return f"⚠️ {user_id} is already sudo."
        acct.sudo.append(int(user_id))
        acct.save_state()
        return f"✅ Sudo added: {user_id}"

    if cmd == "delsudo":
        if not acct.is_owner(from_id):
            return "🚫 Owner only."
        user_id = resolve_user_id(bot, chat_id, parse_target(args[0] if args else None, msg))
        if not user_id:
            return "⚠️ Could not resolve that user."
        if int(user_id) not in acct.sudo:
            return f"⚠️ {user_id} is not in the sudo list."
        acct.sudo.remove(int(user_id))
        acct.save_state()
        return f"🗑 Sudo removed: {user_id}"

    if cmd == "listsudo":
        if not from_id or not acct.is_owner(from_id):
            return "🚫 Owner only."
        if not acct.sudo:
            return "⚠️ Sudo list is empty."
        lines = ["👑 SUDO LIST", "──────────────"]
        for index, sid in enumerate(acct.sudo, start=1):
            lines.append(f"{index}. {sid}")
        lines.append("")
        lines.append(f"Owner: {acct.owner_id}")
        return "\n".join(lines)

    if cmd == "uptime":
        return f"⏱ Uptime: {acct.uptime()}"

    if cmd == "ping":
        return "🏓 Pong."

    if cmd == "status":
        return status_text(acct)

    if cmd == "link":
        link = bot.safe("exportChatInviteLink", {"chat_id": chat_id})
        return f"🔗 {link}" if link else "⚠️ Could not create an invite link."

    if cmd == "glink":
        out = []
        for cid in acct.chat_ids():
            link = bot.safe("exportChatInviteLink", {"chat_id": int(cid)})
            out.append(f"{cid} → {link}" if link else f"{cid} → no access")
        return "\n".join(out) if out else "⚠️ No saved chats."

    return f"⚠️ Unknown command: {cmd}"


# ── loops ─────────────────────────────────────────────────────────────────
def build_title(cs):
    nc = cs.get("nc") or {}
    if nc.get("mode") == "kengnc":
        return (
            KENGNC_PATTERN.replace("{target}", nc.get("target", "Target"))
            .replace("{word}", KENG_WORD)
            .replace("{emoji}", pick(KENG_EMOJIS))
        )
    if nc.get("mode") == "lostnc":
        return (
            LOSTNC_PATTERN.replace("{target}", nc.get("target", "Target"))
            .replace("{word}", LOST_WORD)
            .replace("{emoji}", pick(KENG_EMOJIS))
        )
    texts = nc.get("texts") or ["Target"]
    step = nc.get("step", 0)
    nc["step"] = step + 1
    return f"{pick(TITLE_EMOJIS)} {texts[step % len(texts)]}"


def nc_loop(bot, index):
    while bot.running:
        time.sleep(NC_INTERVAL)
        try:
            acct = bot.acct
            ids = acct.chat_ids()
            for pos, cid in enumerate(ids):
                if pos % max(len(acct.bots), 1) != index:
                    continue
                cs = acct.chats.get(cid, {})
                if not cs.get("nc"):
                    continue
                bot.safe("setChatTitle", {"chat_id": int(cid), "title": build_title(cs)})
        except Exception:
            pass


def spam_loop(bot, index):
    while bot.running:
        time.sleep(SPAM_INTERVAL)
        try:
            acct = bot.acct
            ids = acct.chat_ids()
            for pos, cid in enumerate(ids):
                if pos % max(len(acct.bots), 1) != index:
                    continue
                cs = acct.chats.get(cid, {})
                spam = cs.get("spam") or {}
                if not spam.get("texts"):
                    continue
                body = (
                    pick(spam["texts"])
                    .replace("{target}", spam.get("target") or "Target")
                    .replace("{emoji}", pick(TITLE_EMOJIS))
                )
                bot.safe("sendMessage", {"chat_id": int(cid), "text": body, "disable_web_page_preview": "true"})
        except Exception:
            pass


def watch_raid(bot, msg):
    acct = bot.acct
    chat_id = (msg.get("chat") or {}).get("id")
    raid = (acct.chats.get(str(chat_id)) or {}).get("raid")
    if not raid or not msg.get("from"):
        return

    uid = int(msg["from"].get("id") or 0)
    uname = (msg["from"].get("username") or "").lower()
    hit = (raid.get("targetId") and uid == int(raid["targetId"])) or (
        raid.get("username") and uname == str(raid["username"]).lower()
    )
    if not hit:
        return

    key = f"{acct.username}:{chat_id}"
    message_id = msg.get("message_id")
    if raid.get("last") == message_id:
        return
    raid["last"] = message_id

    def blast():
        who = mention(msg["from"])
        line = raid.get("text")
        if not line:
            step = raid.get("step", 0)
            line = RAID_TEXTS[step % len(RAID_TEXTS)]
            raid["step"] = step + 1
        body = line.replace("{target}", who) if "{target}" in line else f"{who} {line}"
        for pos, entry in enumerate(list(acct.bots)):
            time.sleep(0.06 if pos else 0)
            entry.safe(
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": body,
                    "reply_to_message_id": message_id,
                    "disable_web_page_preview": "true",
                },
            )

    threading.Timer(RAID_DELAY, blast).start()


def handle_message(bot, msg):
    chat = msg.get("chat") or {}
    text = msg.get("text") or ""
    if not chat or not text:
        return

    acct = bot.acct
    chat_id = chat.get("id")
    cs = acct.chat_of(chat_id)
    cs["type"] = chat.get("type")

    watch_raid(bot, msg)

    prefix = next((p for p in PREFIXES if text.startswith(p)), None)
    if not prefix:
        return

    parts = text[len(prefix):].strip().split()
    if not parts:
        return
    cmd = parts[0].lower()
    args = parts[1:]

    is_channel = chat.get("type") == "channel"
    from_id = (msg.get("from") or {}).get("id")

    if not is_channel and not is_authorized(bot, chat_id, from_id):
        bot.send(chat_id, "🚫 You are not allowed to use this bot here.", msg.get("message_id"))
        return

    try:
        out = run_command(bot, chat_id, cmd, args, msg)
    except Exception as err:
        out = f"⚠️ {err}"

    if out:
        bot.send(chat_id, out, msg.get("message_id"))


def poll_loop(bot):
    while bot.running:
        try:
            updates = bot.call(
                "getUpdates",
                {"offset": bot.offset, "timeout": 25, "allowed_updates": '["message","channel_post"]'},
            ) or []
            for update in updates:
                bot.offset = update.get("update_id", bot.offset) + 1
                msg = update.get("message") or update.get("channel_post")
                if msg:
                    handle_message(bot, msg)
        except Flood as flood:
            time.sleep(min(flood.wait, 5.0))
        except Exception:
            time.sleep(3.0)


# ── bot lifecycle ─────────────────────────────────────────────────────────
def start_bots(acct):
    if acct.bots:
        return {"ok": False, "error": "Already running."}
    if not acct.tokens:
        return {"ok": False, "error": "Add at least one token first."}
    if not acct.owner_id:
        return {"ok": False, "error": "Owner id is required."}
    if len(acct.tokens) > MAX_BOTS:
        return {"ok": False, "error": f"Max {MAX_BOTS} bots allowed."}

    started = []
    errors = []
    for token in acct.tokens:
        try:
            info = tg(token, "getMe")
            entry = Bot(acct, token, len(started) + 1)
            entry.info = info or {}
            entry.running = True
            entry.thread = threading.Thread(target=poll_loop, args=(entry,), daemon=True)
            entry.thread.start()
            threading.Thread(target=nc_loop, args=(entry, len(started)), daemon=True).start()
            threading.Thread(target=spam_loop, args=(entry, len(started)), daemon=True).start()
            started.append(entry)
            acct.log(f"bot {entry.index} online @{entry.info.get('username', '?')}")
        except Exception as err:
            errors.append(str(err))
            acct.log(f"token failed: {err}")

    if not started:
        return {"ok": False, "error": f"No token could start — {errors[0] if errors else 'check the tokens.'}"}

    acct.bots = started
    acct.started_at = time.time()
    acct.log(f"started {len(started)} bots")
    return {"ok": True, "count": len(started)}


def stop_bots(acct):
    for entry in acct.bots:
        entry.running = False
    acct.bots = []
    acct.started_at = 0.0
    acct.log("all bots stopped")
    return {"ok": True}


def public_state(acct):
    ids = acct.chat_ids()
    return {
        "username": acct.username,
        "running": bool(acct.bots),
        "ownerId": acct.owner_id or 0,
        "tokenCount": len(acct.tokens),
        "sudoCount": len(acct.sudo),
        "uptime": acct.uptime(),
        "bots": [
            {
                "index": entry.index,
                "username": entry.info.get("username", ""),
                "id": entry.info.get("id", 0),
            }
            for entry in acct.bots
        ],
        "tokens": [
            {
                "index": i + 1,
                "username": (acct.bots[i].info.get("username", "") if i < len(acct.bots) else ""),
                "id": (acct.bots[i].info.get("id", 0) if i < len(acct.bots) else 0),
            }
            for i in range(len(acct.tokens))
        ],
        "chats": [
            {
                "id": cid,
                "type": acct.chats.get(cid, {}).get("type", "unknown"),
                "nc": bool(acct.chats.get(cid, {}).get("nc")),
                "ncMode": (acct.chats.get(cid, {}).get("nc") or {}).get("mode")
                or ("text" if acct.chats.get(cid, {}).get("nc") else ""),
                "spam": bool((acct.chats.get(cid, {}).get("spam") or {}).get("texts")),
                "raid": bool(acct.chats.get(cid, {}).get("raid")),
            }
            for cid in ids
        ],
        "logs": acct.logs[-60:],
    }


# ── http server ───────────────────────────────────────────────────────────
class Panel(BaseHTTPRequestHandler):
    server_version = "LOST"

    def log_message(self, fmt, *args):
        return

    # helpers ---------------------------------------------------------------
    def _send(self, code, body, content_type="application/json; charset=utf-8", cookie=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, value, cookie=None):
        self._send(code, json.dumps(value, ensure_ascii=False), cookie=cookie)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return {}

    def _session_user(self):
        raw = self.headers.get("Cookie") or ""
        for part in raw.split(";"):
            name, _, value = part.strip().partition("=")
            if name == "sid":
                return sessions.get(value)
        return None

    def _account(self):
        username = self._session_user()
        return accounts.get(username) if username else None

    # routes ----------------------------------------------------------------
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path

        if path == "/health":
            return self._json(200, {"ok": True, "users": len(accounts)})

        if path == "/api/state":
            acct = self._account()
            if not acct:
                return self._json(401, {"ok": False, "error": "login required"})
            return self._json(200, public_state(acct))

        if path == "/":
            if self._account():
                self.send_response(302)
                self.send_header("Location", "/dashboard")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            return self._send(200, PANEL_HTML, "text/html; charset=utf-8")

        if path in ("/dashboard", "/dashboard.html", "/commands", "/commands.html") and not self._account():
            self.send_response(302)
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        asset = ASSETS.get(path)
        if asset:
            return self._send(200, asset[1], asset[0])
        return self._send(404, "not found", "text/plain; charset=utf-8")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path

        if path in ("/api/login", "/api/register"):
            body = self._body()
            username = str(body.get("username") or "").strip().lower()
            password = str(body.get("password") or "")

            if not re.fullmatch(r"[a-z0-9_]{3,20}", username):
                return self._json(400, {"ok": False, "error": "Username: 3-20 letters, digits or _"})
            if len(password) < 4:
                return self._json(400, {"ok": False, "error": "Password must be at least 4 characters."})

            with lock:
                if path == "/api/register":
                    if username in accounts:
                        return self._json(400, {"ok": False, "error": "That username is taken."})
                    if len(accounts) >= MAX_ACCOUNTS:
                        return self._json(400, {"ok": False, "error": "Server is full."})
                    salt, digest = hash_password(password)
                    accounts[username] = Account(username, salt, digest)
                    save_accounts()
                else:
                    acct = accounts.get(username)
                    if not acct or not acct.check_password(password):
                        return self._json(401, {"ok": False, "error": "Wrong username or password."})

                sid = secrets.token_urlsafe(24)
                sessions[sid] = username

            cookie = f"sid={sid}; Path=/; HttpOnly; SameSite=Lax; Max-Age=604800"
            return self._json(200, {"ok": True, "username": username}, cookie=cookie)

        if path == "/api/logout":
            sid = None
            for part in (self.headers.get("Cookie") or "").split(";"):
                name, _, value = part.strip().partition("=")
                if name == "sid":
                    sid = value
            if sid:
                sessions.pop(sid, None)
            return self._json(200, {"ok": True}, cookie="sid=; Path=/; Max-Age=0")

        acct = self._account()
        if not acct:
            return self._json(401, {"ok": False, "error": "login required"})

        if path == "/api/config":
            body = self._body()
            tokens = [
                t.strip()
                for t in str(body.get("tokens", "")).replace(",", "\n").split()
                if ":" in t and len(t) > 25
            ]
            owner = int(body.get("ownerId") or 0)

            if not tokens:
                return self._json(400, {"ok": False, "error": "No valid token found."})
            if len(tokens) > MAX_BOTS:
                return self._json(
                    400, {"ok": False, "error": f"Max {MAX_BOTS} bots allowed — you sent {len(tokens)}."}
                )
            if not owner:
                return self._json(400, {"ok": False, "error": "Owner id is required."})
            if acct.bots:
                return self._json(400, {"ok": False, "error": "Stop the bots before changing config."})

            acct.tokens = tokens
            acct.owner_id = owner
            acct.save_state()
            acct.log(f"config saved: {len(tokens)} tokens, owner {owner}")
            return self._json(200, {"ok": True, "tokens": len(tokens), "ownerId": owner})

        if path == "/api/start":
            result = start_bots(acct)
            return self._json(200 if result.get("ok") else 400, result)

        if path == "/api/stop":
            return self._json(200, stop_bots(acct))

        if path == "/api/logs/clear":
            acct.logs = []
            return self._json(200, {"ok": True})

        if path == "/api/bots/delete":
            body = self._body()
            index = int(body.get("index") or 0)
            if index < 1 or index > len(acct.tokens):
                return self._json(400, {"ok": False, "error": "No such bot."})
            stop_bots(acct)
            del acct.tokens[index - 1]
            acct.save_state()
            acct.log(f"bot #{index} deleted")
            return self._json(200, {"ok": True, "tokens": len(acct.tokens)})

        if path == "/api/bots/delete-all":
            stop_bots(acct)
            acct.tokens = []
            acct.save_state()
            acct.log("all bots deleted")
            return self._json(200, {"ok": True, "tokens": 0})

        return self._json(404, {"ok": False, "error": "not found"})


# ── keep alive / deploy helpers ───────────────────────────────────────────
def keep_alive():
    if not SELF_PING_URL:
        return
    url = f"{SELF_PING_URL}/health"
    while True:
        time.sleep(PING_INTERVAL)
        try:
            with urllib.request.urlopen(url, timeout=20) as resp:
                resp.read(1)
        except Exception:
            pass


DOCKERFILE = """# LOST panel — container
FROM python:3.12-slim

WORKDIR /app
COPY Panel.py /app/Panel.py

ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=3000 DATA_DIR=/data
VOLUME ["/data"]

EXPOSE 3000
CMD ["python3", "/app/Panel.py"]
"""


RENDER_YAML = """services:
  - type: web
    name: lost-panel
    runtime: python
    plan: free
    buildCommand: "pip install -r requirements.txt"
    startCommand: "python3 Panel.py"
    healthCheckPath: /health
    envVars:
      - key: PYTHON_VERSION
        value: 3.12.6
      - key: HIDDEN_OWNER_ID
        sync: false
      - key: MAX_ACCOUNTS
        sync: false
      - key: ADMIN_USER
        sync: false
      - key: ADMIN_PASS
        sync: false
      - key: TOKENS
        sync: false
      - key: OWNER_ID
        sync: false
"""

REQUIREMENTS = "# no third-party packages — standard library only\n"


def write_render_files():
    with open(os.path.join(HERE, "render.yaml"), "w", encoding="utf-8") as fh:
        fh.write(RENDER_YAML)
    with open(os.path.join(HERE, "requirements.txt"), "w", encoding="utf-8") as fh:
        fh.write(REQUIREMENTS)
    print("wrote render.yaml and requirements.txt next to this file")


def ensure_render_files():
    """On Render, create the two files the platform expects if they are absent."""
    if not os.environ.get("RENDER"):
        return
    changed = False
    for name, body in (("requirements.txt", REQUIREMENTS), ("render.yaml", RENDER_YAML)):
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
            changed = True
    if changed:
        print("render   → wrote requirements.txt / render.yaml next to this file")


def write_dockerfile():
    with open(os.path.join(HERE, "Dockerfile"), "w", encoding="utf-8") as fh:
        fh.write(DOCKERFILE)
    print("wrote Dockerfile next to this file")


def main():
    import sys

    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass

    if "--docker" in sys.argv:
        write_dockerfile()
        return
    if "--render" in sys.argv:
        write_render_files()
        return

    ensure_render_files()
    os.makedirs(DATA_DIR, exist_ok=True)
    load_accounts()
    seed_env_account()

    threading.Thread(target=keep_alive, daemon=True).start()

    server = None
    bound = 0
    for candidate in [PORT] + [PORT + i for i in range(1, 21)] + [0]:
        try:
            server = ThreadingHTTPServer((HOST, candidate), Panel)
            bound = server.server_address[1]
            break
        except OSError:
            continue

    if not server:
        print("Koi bhi port free nahi mila — panel start nahi ho paya.")
        return

    if bound != PORT:
        print(f"port {PORT} busy tha → panel port {bound} par chalu hai")

    print(f"LOST panel → http://{HOST}:{bound}")
    print(f"data dir   → {DATA_DIR}")
    if not accounts:
        print("pehla account panel se register karo (Register tab)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        for acct in accounts.values():
            stop_bots(acct)
        server.server_close()


if __name__ == "__main__":
    main()
