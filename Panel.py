# -*- coding: utf-8 -*-
import subprocess
import sys
import os

# ✅ Auto-install missing modules
def auto_install(package):
    try:
        __import__(package)
    except ModuleNotFoundError:
        print(f"📦 Installing missing package: {package} ...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ Installed: {package}")

# Auto-install required modules
for mod in ["telebot", "psutil", "requests", "flask"]:
    auto_install(mod)

# --- After auto-install, import all modules safely ---
import telebot
import zipfile
import tempfile
import shutil
from telebot import types
import time
from datetime import datetime, timedelta
import psutil
import sqlite3
import json
import logging
import signal
import threading
import re
import atexit
import requests
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "I'am hosting bot"

def run_flask():
  # Make sure to run on port provided by environment or default to 8080
  port = int(os.environ.get("PORT", 8080))
  app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True # Allows program to exit even if this thread is running
    t.start()
    print("Flask Keep-Alive server started.")
# --- End Flask Keep Alive ---

# --- Configuration ---
TOKEN = '9187279737:AAF9DoY5qDRg2ggs5tAKXkvbNYQJBuIAdRE' # Replace with your actual token
OWNER_ID = 5596271938 # Replace with your Owner ID
ADMIN_ID = 5596271938 # Replace with your Admin ID (can be same as Owner)
YOUR_USERNAME = '@apnibiwikopyaarkruga' # Replace with your Telegram username (without the @)
UPDATE_CHANNEL = 'https://t.me/xLostBots' # Replace with your update channel link

# Folder setup - using absolute paths
BASE_DIR = os.path.abspath(os.path.dirname(__file__)) # Get script's directory
UPLOAD_BOTS_DIR = os.path.join(BASE_DIR, 'upload_bots')
IROTECH_DIR = os.path.join(BASE_DIR, 'inf') # Assuming this name is intentional
DATABASE_PATH = os.path.join(IROTECH_DIR, 'bot_data.db')

# File upload limits
FREE_USER_LIMIT = 30
SUBSCRIBED_USER_LIMIT = 5 # Changed from 10 to 15
ADMIN_LIMIT = 10       # Changed from 50 to 999
OWNER_LIMIT = float('inf') # Changed from 999 to infinity
# FREE_MODE_LIMIT = 2 # Removed as free_mode is removed

# Create necessary directories
os.makedirs(UPLOAD_BOTS_DIR, exist_ok=True)
os.makedirs(IROTECH_DIR, exist_ok=True)

# Initialize bot
bot = telebot.TeleBot(TOKEN)

# ==================== FONT PATCH START ====================
# Har outgoing message aur button bold italic font me jaata hai:
# har word ka pehla letter capital italic, baaki lowercase italic.
# Code, /commands, URLs, @mentions, file names aur ALL_CAPS naam waise hi rehte hain.
_FONT_AZ = "abcdefghijklmnopqrstuvwxyz"
_FONT_UP = "𝐴𝐵𝐶𝐷𝐸𝐹𝐺𝐻𝐼𝐽𝐾𝐿𝑀𝑁𝑂𝑃𝑄𝑅𝑆𝑇𝑈𝑉𝑊𝑋𝑌𝑍"
_FONT_LOW = "𝑎𝑏𝑐𝑑𝑒𝑓𝑔ℎ𝑖𝑗𝑘𝑙𝑚𝑛𝑜𝑝𝑞𝑟𝑠𝑡𝑢𝑣𝑤𝑥𝑦𝑧"
_FONT_UP_MAP = dict(zip(_FONT_AZ, _FONT_UP))
_FONT_LOW_MAP = dict(zip(_FONT_AZ, _FONT_LOW))

_FONT_PROTECT = re.compile(
    r"<code>.*?</code>"
    r"|<pre>.*?</pre>"
    r"|`[^`\n]*`"
    r"|</?[A-Za-z][^>]*>"
    r"|&lt;[^&]*?&gt;"
    r"|&[A-Za-z]+;|&#\d+;"
    r"|https?://\S+"
    r"|(?<![\w/])/[A-Za-z_]\w*"
    r"|@\w+"
    r"|(?<![A-Za-z])[A-Z][A-Z0-9_]{1,}(?![A-Za-z])"
    r"|[A-Za-z0-9_.-]*\.(?:py|java|js|mjs|cjs|ts|zip|tar|gz|tgz|txt|md|json|yaml|yml|env|toml|cfg|ini|xml|jar|log|db|sql|html|css|sh|bat|exe|dll|so|db)\b",
    re.DOTALL,
)


def _font_chunk(chunk):
    pieces = []
    for word in re.split(r"(\s+)", chunk):
        if not word or word.isspace():
            pieces.append(word)
            continue
        chars = list(word)
        first = True
        for index, char in enumerate(chars):
            if not char.isalpha():
                continue
            lower = char.lower()
            if first:
                chars[index] = _FONT_UP_MAP.get(lower, char.upper())
                first = False
            else:
                chars[index] = _FONT_LOW_MAP.get(lower, lower)
        pieces.append("".join(chars))
    return "".join(pieces)


def style_text(text):
    """Bold italic font. Protected parts (code, commands, ids) ko chhod deta hai."""
    if not isinstance(text, str) or not text:
        return text
    out = []
    last = 0
    for match in _FONT_PROTECT.finditer(text):
        out.append(_font_chunk(text[last:match.start()]))
        out.append(match.group(0))
        last = match.end()
    out.append(_font_chunk(text[last:]))
    return "".join(out)


def style_markup(markup):
    """Inline / reply keyboard ke button labels par bhi wahi font."""
    keyboard = getattr(markup, "keyboard", None)
    if not keyboard:
        return markup
    for row in keyboard:
        for button in row:
            label = getattr(button, "text", None)
            if isinstance(label, str) and label:
                button.text = style_text(label)
    return markup


# ---- buttons: banate waqt hi font laga do ----
_orig_inline_button_init = types.InlineKeyboardButton.__init__


def _inline_button_init(self, text, *args, **kwargs):
    _orig_inline_button_init(self, style_text(text), *args, **kwargs)


types.InlineKeyboardButton.__init__ = _inline_button_init

_orig_keyboard_button_init = types.KeyboardButton.__init__


def _keyboard_button_init(self, text, *args, **kwargs):
    _orig_keyboard_button_init(self, style_text(text), *args, **kwargs)


types.KeyboardButton.__init__ = _keyboard_button_init

# ---- messages: har send/edit par font ----
_orig_send_message = telebot.TeleBot.send_message


def _patched_send_message(self, *args, **kwargs):
    if len(args) >= 2:
        args = (args[0], style_text(args[1])) + tuple(args[2:])
    elif "text" in kwargs:
        kwargs["text"] = style_text(kwargs["text"])
    if kwargs.get("reply_markup") is not None:
        kwargs["reply_markup"] = style_markup(kwargs["reply_markup"])
    return _orig_send_message(self, *args, **kwargs)


telebot.TeleBot.send_message = _patched_send_message

_orig_reply_to = telebot.TeleBot.reply_to


def _patched_reply_to(self, *args, **kwargs):
    if len(args) >= 2:
        args = (args[0], style_text(args[1])) + tuple(args[2:])
    elif "text" in kwargs:
        kwargs["text"] = style_text(kwargs["text"])
    if kwargs.get("reply_markup") is not None:
        kwargs["reply_markup"] = style_markup(kwargs["reply_markup"])
    return _orig_reply_to(self, *args, **kwargs)


telebot.TeleBot.reply_to = _patched_reply_to

_orig_edit_text = telebot.TeleBot.edit_message_text


def _patched_edit_message_text(self, *args, **kwargs):
    if len(args) >= 1:
        args = (style_text(args[0]),) + tuple(args[1:])
    elif "text" in kwargs:
        kwargs["text"] = style_text(kwargs["text"])
    if kwargs.get("reply_markup") is not None:
        kwargs["reply_markup"] = style_markup(kwargs["reply_markup"])
    return _orig_edit_text(self, *args, **kwargs)


telebot.TeleBot.edit_message_text = _patched_edit_message_text

for _media_name in ("send_photo", "send_document", "send_video", "send_animation"):
    _orig_media = getattr(telebot.TeleBot, _media_name, None)
    if _orig_media is None:
        continue

    def _make_media_wrapper(original):
        def _wrapper(self, *args, **kwargs):
            if kwargs.get("caption"):
                kwargs["caption"] = style_text(kwargs["caption"])
            if kwargs.get("reply_markup") is not None:
                kwargs["reply_markup"] = style_markup(kwargs["reply_markup"])
            return original(self, *args, **kwargs)

        return _wrapper

    setattr(telebot.TeleBot, _media_name, _make_media_wrapper(_orig_media))
# ==================== FONT PATCH END ====================

# ==================== GATE: DM ONLY + FORCE JOIN + FREE MODE ====================
FREE_MODE = False            # True = subscription bypass, FREE_MODE_LIMIT apply
FREE_MODE_LIMIT = 2

FORCE_JOIN_ENABLED = True
FORCE_JOIN_CHANNEL = '@xLostBots'                  # channel username or -100... id
FORCE_JOIN_LINK = 'https://t.me/xLostBots'
JOIN_CACHE = {}
JOIN_CACHE_TTL = 300         # seconds

DM_ONLY_TEXT = "DM only ❤️‍🔥"   # DM only ❤️‍🔥


def is_channel_member(user_id):
    """Force join check, 5 min cache. API fail ho to user ko rok mat."""
    if not FORCE_JOIN_ENABLED:
        return True
    now = time.time()
    cached = JOIN_CACHE.get(user_id)
    if cached and now - cached[0] < JOIN_CACHE_TTL:
        return cached[1]
    try:
        member = bot.get_chat_member(FORCE_JOIN_CHANNEL, user_id)
        status = getattr(member, "status", "")
        ok = status in ("member", "administrator", "creator")
    except Exception as e:
        logger.warning(f"Force join check failed for {user_id}: {e}")
        return True
    JOIN_CACHE[user_id] = (now, ok)
    return ok


def send_join_prompt(message):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("📢 Join Channel", url=FORCE_JOIN_LINK))
    markup.add(types.InlineKeyboardButton("✅ Check", callback_data='check_join'))
    try:
        bot.reply_to(message, "⚠️ Join the channel first, then tap Check.", reply_markup=markup)
    except Exception as e:
        logger.error(f"Join prompt failed: {e}")


def _entry_guard(message):
    """True = aage badho. False = reply bhej diya, handler ruk jaye."""
    try:
        chat_type = getattr(getattr(message, "chat", None), "type", "private")
        if chat_type != "private":
            try:
                bot.reply_to(message, DM_ONLY_TEXT)
            except Exception:
                pass
            return False
        user_id = getattr(getattr(message, "from_user", None), "id", None)
        if user_id is None:
            return True
        if user_id == OWNER_ID or user_id in admin_ids:
            return True
        if not is_channel_member(user_id):
            send_join_prompt(message)
            return False
        return True
    except Exception as e:
        logger.error(f"Guard error: {e}", exc_info=True)
        return True


_orig_message_handler = bot.message_handler


def _guarded_message_handler(*args, **kwargs):
    decorator = _orig_message_handler(*args, **kwargs)

    def wrapper(func):
        def guarded(message, *a, **k):
            if not _entry_guard(message):
                return
            return func(message, *a, **k)

        return decorator(guarded)

    return wrapper


bot.message_handler = _guarded_message_handler

_orig_callback_handler = bot.callback_query_handler


def _guarded_callback_handler(*args, **kwargs):
    decorator = _orig_callback_handler(*args, **kwargs)

    def wrapper(func):
        def guarded(call, *a, **k):
            if getattr(call, "data", "") == 'check_join':
                return func(call, *a, **k)
            if not _entry_guard(call.message):
                try:
                    bot.answer_callback_query(call.id, DM_ONLY_TEXT, show_alert=True)
                except Exception:
                    pass
                return
            return func(call, *a, **k)

        return decorator(guarded)

    return wrapper


bot.callback_query_handler = _guarded_callback_handler
# ==================== END GATE ====================



# --- Data structures ---
bot_scripts = {} # Stores info about running scripts {script_key: info_dict}
user_subscriptions = {} # {user_id: {'expiry': datetime_object}}
user_files = {} # {user_id: [(file_name, file_type), ...]}
active_users = set() # Set of all user IDs that have interacted with the bot
admin_ids = {ADMIN_ID, OWNER_ID} # Set of admin IDs
bot_locked = False
# free_mode = False # Removed free_mode

# --- Logging Setup ---
# Configure basic logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Command Button Layouts (ReplyKeyboardMarkup) ---
COMMAND_BUTTONS_LAYOUT_USER_SPEC = [
    ["📢 Updates Channel"],
    ["📤 Upload File", "📂 Check Files"],
    ["⚡ Bot Speed", "📊 Statistics"], # Statistics button kept for users, logic will restrict if not admin
    ["📞 Contact Owner"]
]
ADMIN_COMMAND_BUTTONS_LAYOUT_USER_SPEC = [
    ["📢 Updates Channel"],
    ["📤 Upload File", "📂 Check Files"],
    ["⚡ Bot Speed", "📊 Statistics"],
    ["💳 Subscriptions", "📢 Broadcast"],
    ["🔒 Lock Bot", "🟢 Running All Code"], # Changed "Free Mode" to "Running All Code"
    ["👑 Admin Panel", "📞 Contact Owner"]
]

# --- Database Setup ---
def init_db():
    """Initialize the database with required tables"""
    logger.info(f"Initializing database at: {DATABASE_PATH}")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False) # Allow access from multiple threads
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS subscriptions
                     (user_id INTEGER PRIMARY KEY, expiry TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_files
                     (user_id INTEGER, file_name TEXT, file_type TEXT,
                      PRIMARY KEY (user_id, file_name))''')
        c.execute('''CREATE TABLE IF NOT EXISTS active_users
                     (user_id INTEGER PRIMARY KEY)''')
        c.execute('''CREATE TABLE IF NOT EXISTS admins
                     (user_id INTEGER PRIMARY KEY)''') # Added admins table
        # Ensure owner and initial admin are in admins table
        c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (OWNER_ID,))
        if ADMIN_ID != OWNER_ID:
             c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (ADMIN_ID,))
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"❌ Database initialization error: {e}", exc_info=True)

def load_data():
    """Load data from database into memory"""
    logger.info("Loading data from database...")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()

        # Load subscriptions
        c.execute('SELECT user_id, expiry FROM subscriptions')
        for user_id, expiry in c.fetchall():
            try:
                user_subscriptions[user_id] = {'expiry': datetime.fromisoformat(expiry)}
            except ValueError:
                logger.warning(f"⚠️ Invalid expiry date format for user {user_id}: {expiry}. Skipping.")

        # Load user files
        c.execute('SELECT user_id, file_name, file_type FROM user_files')
        for user_id, file_name, file_type in c.fetchall():
            if user_id not in user_files:
                user_files[user_id] = []
            user_files[user_id].append((file_name, file_type))

        # Load active users
        c.execute('SELECT user_id FROM active_users')
        active_users.update(user_id for (user_id,) in c.fetchall())

        # Load admins
        c.execute('SELECT user_id FROM admins')
        admin_ids.update(user_id for (user_id,) in c.fetchall()) # Load admins into the set

        conn.close()
        logger.info(f"Data loaded: {len(active_users)} users, {len(user_subscriptions)} subscriptions, {len(admin_ids)} admins.")
    except Exception as e:
        logger.error(f"❌ Error loading data: {e}", exc_info=True)

# Initialize DB and Load Data at startup
init_db()
load_data()
# --- End Database Setup ---

# --- Helper Functions ---
def get_user_folder(user_id):
    """Get or create user's folder for storing files"""
    user_folder = os.path.join(UPLOAD_BOTS_DIR, str(user_id))
    os.makedirs(user_folder, exist_ok=True)
    return user_folder

def get_user_file_limit(user_id):
    """Get the file upload limit for a user"""
    if user_id == OWNER_ID: return OWNER_LIMIT
    if user_id in admin_ids: return ADMIN_LIMIT
    if FREE_MODE: return FREE_MODE_LIMIT
    if user_id in user_subscriptions and user_subscriptions[user_id]['expiry'] > datetime.now():
        return SUBSCRIBED_USER_LIMIT
    return FREE_USER_LIMIT

def get_user_file_count(user_id):
    """Get the number of files uploaded by a user"""
    return len(user_files.get(user_id, []))

def is_bot_running(script_owner_id, file_name): # Parameter renamed for clarity
    """Check if a bot script is currently running for a specific user"""
    script_key = f"{script_owner_id}_{file_name}" # Key uses script_owner_id
    script_info = bot_scripts.get(script_key)
    if script_info and script_info.get('process'):
        try:
            proc = psutil.Process(script_info['process'].pid)
            is_running = proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
            if not is_running:
                logger.warning(f"Process {script_info['process'].pid} for {script_key} found in memory but not running/zombie. Cleaning up.")
                if 'log_file' in script_info and hasattr(script_info['log_file'], 'close') and not script_info['log_file'].closed:
                    try:
                        script_info['log_file'].close()
                    except Exception as log_e:
                        logger.error(f"Error closing log file during zombie cleanup {script_key}: {log_e}")
                if script_key in bot_scripts:
                    del bot_scripts[script_key]
            return is_running
        except psutil.NoSuchProcess:
            logger.warning(f"Process for {script_key} not found (NoSuchProcess). Cleaning up.")
            if 'log_file' in script_info and hasattr(script_info['log_file'], 'close') and not script_info['log_file'].closed:
                try:
                     script_info['log_file'].close()
                except Exception as log_e:
                     logger.error(f"Error closing log file during cleanup of non-existent process {script_key}: {log_e}")
            if script_key in bot_scripts:
                 del bot_scripts[script_key]
            return False
        except Exception as e:
            logger.error(f"Error checking process status for {script_key}: {e}", exc_info=True)
            return False
    return False


def kill_process_tree(process_info):
    """Kill a process and all its children, ensuring log file is closed."""
    pid = None
    log_file_closed = False
    script_key = process_info.get('script_key', 'N/A') 

    try:
        if 'log_file' in process_info and hasattr(process_info['log_file'], 'close') and not process_info['log_file'].closed:
            try:
                process_info['log_file'].close()
                log_file_closed = True
                logger.info(f"Closed log file for {script_key} (PID: {process_info.get('process', {}).get('pid', 'N/A')})")
            except Exception as log_e:
                logger.error(f"Error closing log file during kill for {script_key}: {log_e}")

        process = process_info.get('process')
        if process and hasattr(process, 'pid'):
           pid = process.pid
           if pid: 
                try:
                    parent = psutil.Process(pid)
                    children = parent.children(recursive=True)
                    logger.info(f"Attempting to kill process tree for {script_key} (PID: {pid}, Children: {[c.pid for c in children]})")

                    for child in children:
                        try:
                            child.terminate()
                            logger.info(f"Terminated child process {child.pid} for {script_key}")
                        except psutil.NoSuchProcess:
                            logger.warning(f"Child process {child.pid} for {script_key} already gone.")
                        except Exception as e:
                            logger.error(f"Error terminating child {child.pid} for {script_key}: {e}. Trying kill...")
                            try: child.kill(); logger.info(f"Killed child process {child.pid} for {script_key}")
                            except Exception as e2: logger.error(f"Failed to kill child {child.pid} for {script_key}: {e2}")

                    gone, alive = psutil.wait_procs(children, timeout=1)
                    for p in alive:
                        logger.warning(f"Child process {p.pid} for {script_key} still alive. Killing.")
                        try: p.kill()
                        except Exception as e: logger.error(f"Failed to kill child {p.pid} for {script_key} after wait: {e}")

                    try:
                        parent.terminate()
                        logger.info(f"Terminated parent process {pid} for {script_key}")
                        try: parent.wait(timeout=1)
                        except psutil.TimeoutExpired:
                            logger.warning(f"Parent process {pid} for {script_key} did not terminate. Killing.")
                            parent.kill()
                            logger.info(f"Killed parent process {pid} for {script_key}")
                    except psutil.NoSuchProcess:
                        logger.warning(f"Parent process {pid} for {script_key} already gone.")
                    except Exception as e:
                        logger.error(f"Error terminating parent {pid} for {script_key}: {e}. Trying kill...")
                        try: parent.kill(); logger.info(f"Killed parent process {pid} for {script_key}")
                        except Exception as e2: logger.error(f"Failed to kill parent {pid} for {script_key}: {e2}")

                except psutil.NoSuchProcess:
                    logger.warning(f"Process {pid or 'N/A'} for {script_key} not found during kill. Already terminated?")
           else: logger.error(f"Process PID is None for {script_key}.")
        elif log_file_closed: logger.warning(f"Process object missing for {script_key}, but log file closed.")
        else: logger.error(f"Process object missing for {script_key}, and no log file. Cannot kill.")
    except Exception as e:
        logger.error(f"❌ Unexpected error killing process tree for PID {pid or 'N/A'} ({script_key}): {e}", exc_info=True)

# --- Automatic Package Installation & Script Running ---

def attempt_install_pip(module_name, message):
    package_name = TELEGRAM_MODULES.get(module_name.lower(), module_name) 
    if package_name is None: 
        logger.info(f"Module '{module_name}' is core. Skipping pip install.")
        return False 
    try:
        bot.reply_to(message, f"🐍 Module `{module_name}` not found. Installing `{package_name}`...", parse_mode='Markdown')
        command = [sys.executable, '-m', 'pip', 'install', package_name]
        logger.info(f"Running install: {' '.join(command)}")
        result = subprocess.run(command, capture_output=True, text=True, check=False, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            logger.info(f"Installed {package_name}. Output:\n{result.stdout}")
            bot.reply_to(message, f"✅ Package `{package_name}` (for `{module_name}`) installed.", parse_mode='Markdown')
            return True
        else:
            error_msg = f"❌ Failed to install `{package_name}` for `{module_name}`.\nLog:\n```\n{result.stderr or result.stdout}\n```"
            logger.error(error_msg)
            if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
            bot.reply_to(message, error_msg, parse_mode='Markdown')
            return False
    except Exception as e:
        error_msg = f"❌ Error installing `{package_name}`: {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message, error_msg)
        return False

def attempt_install_npm(module_name, user_folder, message):
    try:
        bot.reply_to(message, f"🟠 Node package `{module_name}` not found. Installing locally...", parse_mode='Markdown')
        command = ['npm', 'install', module_name]
        logger.info(f"Running npm install: {' '.join(command)} in {user_folder}")
        result = subprocess.run(command, capture_output=True, text=True, check=False, cwd=user_folder, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            logger.info(f"Installed {module_name}. Output:\n{result.stdout}")
            bot.reply_to(message, f"✅ Node package `{module_name}` installed locally.", parse_mode='Markdown')
            return True
        else:
            error_msg = f"❌ Failed to install Node package `{module_name}`.\nLog:\n```\n{result.stderr or result.stdout}\n```"
            logger.error(error_msg)
            if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
            bot.reply_to(message, error_msg, parse_mode='Markdown')
            return False
    except FileNotFoundError:
         error_msg = "❌ Error: 'npm' not found. Ensure Node.js/npm are installed and in PATH."
         logger.error(error_msg)
         bot.reply_to(message, error_msg)
         return False
    except Exception as e:
        error_msg = f"❌ Error installing Node package `{module_name}`: {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message, error_msg)
        return False

def run_script(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt=1):
    """Run Python script. script_owner_id is used for the script_key. message_obj_for_reply is for sending feedback."""
    max_attempts = 2 
    if attempt > max_attempts:
        bot.reply_to(message_obj_for_reply, f"❌ Failed to run '{file_name}' after {max_attempts} attempts. Check logs.")
        return

    script_key = f"{script_owner_id}_{file_name}"
    logger.info(f"Attempt {attempt} to run Python script: {script_path} (Key: {script_key}) for user {script_owner_id}")

    try:
        if not os.path.exists(script_path):
             bot.reply_to(message_obj_for_reply, f"❌ Error: Script '{file_name}' not found at '{script_path}'!")
             logger.error(f"Script not found: {script_path} for user {script_owner_id}")
             if script_owner_id in user_files:
                 user_files[script_owner_id] = [f for f in user_files.get(script_owner_id, []) if f[0] != file_name]
             remove_user_file_db(script_owner_id, file_name)
             return

        if attempt == 1:
            check_command = [sys.executable, script_path]
            logger.info(f"Running Python pre-check: {' '.join(check_command)}")
            check_proc = None
            try:
                check_proc = subprocess.Popen(check_command, cwd=user_folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
                stdout, stderr = check_proc.communicate(timeout=5)
                return_code = check_proc.returncode
                logger.info(f"Python Pre-check early. RC: {return_code}. Stderr: {stderr[:200]}...")
                if return_code != 0 and stderr:
                    match_py = re.search(r"ModuleNotFoundError: No module named '(.+?)'", stderr)
                    if match_py:
                        module_name = match_py.group(1).strip().strip("'\"")
                        logger.info(f"Detected missing Python module: {module_name}")
                        if attempt_install_pip(module_name, message_obj_for_reply):
                            logger.info(f"Install OK for {module_name}. Retrying run_script...")
                            bot.reply_to(message_obj_for_reply, f"🔄 Install successful. Retrying '{file_name}'...")
                            time.sleep(2)
                            threading.Thread(target=run_script, args=(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt + 1)).start()
                            return
                        else:
                            bot.reply_to(message_obj_for_reply, f"❌ Install failed. Cannot run '{file_name}'.")
                            return
                    else:
                         error_summary = stderr[:500]
                         bot.reply_to(message_obj_for_reply, f"❌ Error in script pre-check for '{file_name}':\n```\n{error_summary}\n```\nFix the script.", parse_mode='Markdown')
                         return
            except subprocess.TimeoutExpired:
                logger.info("Python Pre-check timed out (>5s), imports likely OK. Killing check process.")
                if check_proc and check_proc.poll() is None: check_proc.kill(); check_proc.communicate()
                logger.info("Python Check process killed. Proceeding to long run.")
            except FileNotFoundError:
                 logger.error(f"Python interpreter not found: {sys.executable}")
                 bot.reply_to(message_obj_for_reply, f"❌ Error: Python interpreter '{sys.executable}' not found.")
                 return
            except Exception as e:
                 logger.error(f"Error in Python pre-check for {script_key}: {e}", exc_info=True)
                 bot.reply_to(message_obj_for_reply, f"❌ Unexpected error in script pre-check for '{file_name}': {e}")
                 return
            finally:
                 if check_proc and check_proc.poll() is None:
                     logger.warning(f"Python Check process {check_proc.pid} still running. Killing.")
                     check_proc.kill(); check_proc.communicate()

        logger.info(f"Starting long-running Python process for {script_key}")
        log_file_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        log_file = None; process = None
        try: log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        except Exception as e:
             logger.error(f"Failed to open log file '{log_file_path}' for {script_key}: {e}", exc_info=True)
             bot.reply_to(message_obj_for_reply, f"❌ Failed to open log file '{log_file_path}': {e}")
             return
        try:
            startupinfo = None; creationflags = 0
            if os.name == 'nt':
                 startupinfo = subprocess.STARTUPINFO(); startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                 startupinfo.wShowWindow = subprocess.SW_HIDE
            process = subprocess.Popen(
                [sys.executable, script_path], cwd=user_folder, stdout=log_file, stderr=log_file,
                stdin=subprocess.PIPE, startupinfo=startupinfo, creationflags=creationflags,
                encoding='utf-8', errors='ignore'
            )
            logger.info(f"Started Python process {process.pid} for {script_key}")
            bot_scripts[script_key] = {
                'process': process, 'log_file': log_file, 'file_name': file_name,
                'chat_id': message_obj_for_reply.chat.id, # Chat ID for potential future direct replies from script, defaults to admin/triggering user
                'script_owner_id': script_owner_id, # Actual owner of the script
                'start_time': datetime.now(), 'user_folder': user_folder, 'type': 'py', 'script_key': script_key
            }
            bot.reply_to(message_obj_for_reply, f"✅ Python script '{file_name}' started! (PID: {process.pid}) (For User: {script_owner_id})")
        except FileNotFoundError:
             logger.error(f"Python interpreter {sys.executable} not found for long run {script_key}")
             bot.reply_to(message_obj_for_reply, f"❌ Error: Python interpreter '{sys.executable}' not found.")
             if log_file and not log_file.closed: log_file.close()
             if script_key in bot_scripts: del bot_scripts[script_key]
        except Exception as e:
            if log_file and not log_file.closed: log_file.close()
            error_msg = f"❌ Error starting Python script '{file_name}': {str(e)}"
            logger.error(error_msg, exc_info=True)
            bot.reply_to(message_obj_for_reply, error_msg)
            if process and process.poll() is None:
                 logger.warning(f"Killing potentially started Python process {process.pid} for {script_key}")
                 kill_process_tree({'process': process, 'log_file': log_file, 'script_key': script_key})
            if script_key in bot_scripts: del bot_scripts[script_key]
    except Exception as e:
        error_msg = f"❌ Unexpected error running Python script '{file_name}': {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message_obj_for_reply, error_msg)
        if script_key in bot_scripts:
             logger.warning(f"Cleaning up {script_key} due to error in run_script.")
             kill_process_tree(bot_scripts[script_key])
             del bot_scripts[script_key]

def run_js_script(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt=1):
    """Run JS script. script_owner_id is used for the script_key. message_obj_for_reply is for sending feedback."""
    max_attempts = 2
    if attempt > max_attempts:
        bot.reply_to(message_obj_for_reply, f"❌ Failed to run '{file_name}' after {max_attempts} attempts. Check logs.")
        return

    script_key = f"{script_owner_id}_{file_name}"
    logger.info(f"Attempt {attempt} to run JS script: {script_path} (Key: {script_key}) for user {script_owner_id}")

    try:
        if not os.path.exists(script_path):
             bot.reply_to(message_obj_for_reply, f"❌ Error: Script '{file_name}' not found at '{script_path}'!")
             logger.error(f"JS Script not found: {script_path} for user {script_owner_id}")
             if script_owner_id in user_files:
                 user_files[script_owner_id] = [f for f in user_files.get(script_owner_id, []) if f[0] != file_name]
             remove_user_file_db(script_owner_id, file_name)
             return

        if attempt == 1:
            check_command = ['node', script_path]
            logger.info(f"Running JS pre-check: {' '.join(check_command)}")
            check_proc = None
            try:
                check_proc = subprocess.Popen(check_command, cwd=user_folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
                stdout, stderr = check_proc.communicate(timeout=5)
                return_code = check_proc.returncode
                logger.info(f"JS Pre-check early. RC: {return_code}. Stderr: {stderr[:200]}...")
                if return_code != 0 and stderr:
                    match_js = re.search(r"Cannot find module '(.+?)'", stderr)
                    if match_js:
                        module_name = match_js.group(1).strip().strip("'\"")
                        if not module_name.startswith('.') and not module_name.startswith('/'):
                             logger.info(f"Detected missing Node module: {module_name}")
                             if attempt_install_npm(module_name, user_folder, message_obj_for_reply):
                                 logger.info(f"NPM Install OK for {module_name}. Retrying run_js_script...")
                                 bot.reply_to(message_obj_for_reply, f"🔄 NPM Install successful. Retrying '{file_name}'...")
                                 time.sleep(2)
                                 threading.Thread(target=run_js_script, args=(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt + 1)).start()
                                 return
                             else:
                                 bot.reply_to(message_obj_for_reply, f"❌ NPM Install failed. Cannot run '{file_name}'.")
                                 return
                        else: logger.info(f"Skipping npm install for relative/core: {module_name}")
                    error_summary = stderr[:500]
                    bot.reply_to(message_obj_for_reply, f"❌ Error in JS script pre-check for '{file_name}':\n```\n{error_summary}\n```\nFix script or install manually.", parse_mode='Markdown')
                    return
            except subprocess.TimeoutExpired:
                logger.info("JS Pre-check timed out (>5s), imports likely OK. Killing check process.")
                if check_proc and check_proc.poll() is None: check_proc.kill(); check_proc.communicate()
                logger.info("JS Check process killed. Proceeding to long run.")
            except FileNotFoundError:
                 error_msg = "❌ Error: 'node' not found. Ensure Node.js is installed for JS files."
                 logger.error(error_msg)
                 bot.reply_to(message_obj_for_reply, error_msg)
                 return
            except Exception as e:
                 logger.error(f"Error in JS pre-check for {script_key}: {e}", exc_info=True)
                 bot.reply_to(message_obj_for_reply, f"❌ Unexpected error in JS pre-check for '{file_name}': {e}")
                 return
            finally:
                 if check_proc and check_proc.poll() is None:
                     logger.warning(f"JS Check process {check_proc.pid} still running. Killing.")
                     check_proc.kill(); check_proc.communicate()

        logger.info(f"Starting long-running JS process for {script_key}")
        log_file_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        log_file = None; process = None
        try: log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        except Exception as e:
            logger.error(f"Failed to open log file '{log_file_path}' for JS script {script_key}: {e}", exc_info=True)
            bot.reply_to(message_obj_for_reply, f"❌ Failed to open log file '{log_file_path}': {e}")
            return
        try:
            startupinfo = None; creationflags = 0
            if os.name == 'nt':
                 startupinfo = subprocess.STARTUPINFO(); startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                 startupinfo.wShowWindow = subprocess.SW_HIDE
            process = subprocess.Popen(
                ['node', script_path], cwd=user_folder, stdout=log_file, stderr=log_file,
                stdin=subprocess.PIPE, startupinfo=startupinfo, creationflags=creationflags,
                encoding='utf-8', errors='ignore'
            )
            logger.info(f"Started JS process {process.pid} for {script_key}")
            bot_scripts[script_key] = {
                'process': process, 'log_file': log_file, 'file_name': file_name,
                'chat_id': message_obj_for_reply.chat.id, # Chat ID for potential future direct replies
                'script_owner_id': script_owner_id, # Actual owner of the script
                'start_time': datetime.now(), 'user_folder': user_folder, 'type': 'js', 'script_key': script_key
            }
            bot.reply_to(message_obj_for_reply, f"✅ JS script '{file_name}' started! (PID: {process.pid}) (For User: {script_owner_id})")
        except FileNotFoundError:
             error_msg = "❌ Error: 'node' not found for long run. Ensure Node.js is installed."
             logger.error(error_msg)
             if log_file and not log_file.closed: log_file.close()
             bot.reply_to(message_obj_for_reply, error_msg)
             if script_key in bot_scripts: del bot_scripts[script_key]
        except Exception as e:
            if log_file and not log_file.closed: log_file.close()
            error_msg = f"❌ Error starting JS script '{file_name}': {str(e)}"
            logger.error(error_msg, exc_info=True)
            bot.reply_to(message_obj_for_reply, error_msg)
            if process and process.poll() is None:
                 logger.warning(f"Killing potentially started JS process {process.pid} for {script_key}")
                 kill_process_tree({'process': process, 'log_file': log_file, 'script_key': script_key})
            if script_key in bot_scripts: del bot_scripts[script_key]
    except Exception as e:
        error_msg = f"❌ Unexpected error running JS script '{file_name}': {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message_obj_for_reply, error_msg)
        if script_key in bot_scripts:
             logger.warning(f"Cleaning up {script_key} due to error in run_js_script.")
             kill_process_tree(bot_scripts[script_key])
             del bot_scripts[script_key]

# --- Map Telegram import names to actual PyPI package names ---
TELEGRAM_MODULES = {
    # Main Bot Frameworks
    'telebot': 'pyTelegramBotAPI',
    'telegram': 'python-telegram-bot',
    'python_telegram_bot': 'python-telegram-bot',
    'aiogram': 'aiogram',
    'pyrogram': 'pyrogram',
    'telethon': 'telethon',
    'telethon.sync': 'telethon', # Handle specific imports
    'from telethon.sync import telegramclient': 'telethon', # Example

    # Additional Libraries (add more specific mappings if import name differs)
    'telepot': 'telepot',
    'pytg': 'pytg',
    'tgcrypto': 'tgcrypto',
    'telegram_upload': 'telegram-upload',
    'telegram_send': 'telegram-send',
    'telegram_text': 'telegram-text',

    # MTProto & Low-Level
    'mtproto': 'telegram-mtproto', # Example, check actual package name
    'tl': 'telethon',  # Part of Telethon, install 'telethon'

    # Utilities & Helpers (examples, verify package names)
    'telegram_utils': 'telegram-utils',
    'telegram_logger': 'telegram-logger',
    'telegram_handlers': 'python-telegram-handlers',

    # Database Integrations (examples)
    'telegram_redis': 'telegram-redis',
    'telegram_sqlalchemy': 'telegram-sqlalchemy',

    # Payment & E-commerce (examples)
    'telegram_payment': 'telegram-payment',
    'telegram_shop': 'telegram-shop-sdk',

    # Testing & Debugging (examples)
    'pytest_telegram': 'pytest-telegram',
    'telegram_debug': 'telegram-debug',

    # Scraping & Analytics (examples)
    'telegram_scraper': 'telegram-scraper',
    'telegram_analytics': 'telegram-analytics',

    # NLP & AI (examples)
    'telegram_nlp': 'telegram-nlp-toolkit',
    'telegram_ai': 'telegram-ai', # Assuming this exists

    # Web & API Integration (examples)
    'telegram_api': 'telegram-api-client',
    'telegram_web': 'telegram-web-integration',

    # Gaming & Interactive (examples)
    'telegram_games': 'telegram-games',
    'telegram_quiz': 'telegram-quiz-bot',

    # File & Media Handling (examples)
    'telegram_ffmpeg': 'telegram-ffmpeg',
    'telegram_media': 'telegram-media-utils',

    # Security & Encryption (examples)
    'telegram_2fa': 'telegram-twofa',
    'telegram_crypto': 'telegram-crypto-bot',

    # Localization & i18n (examples)
    'telegram_i18n': 'telegram-i18n',
    'telegram_translate': 'telegram-translate',

    # Common non-telegram examples
    'bs4': 'beautifulsoup4',
    'requests': 'requests',
    'pillow': 'Pillow', # Note the capitalization difference
    'cv2': 'opencv-python', # Common import name for OpenCV
    'yaml': 'PyYAML',
    'dotenv': 'python-dotenv',
    'dateutil': 'python-dateutil',
    'pandas': 'pandas',
    'numpy': 'numpy',
    'flask': 'Flask',
    'django': 'Django',
    'sqlalchemy': 'SQLAlchemy',
    'asyncio': None, # Core module, should not be installed
    'json': None,    # Core module
    'datetime': None,# Core module
    'os': None,      # Core module
    'sys': None,     # Core module
    're': None,      # Core module
    'time': None,    # Core module
    'math': None,    # Core module
    'random': None,  # Core module
    'logging': None, # Core module
    'threading': None,# Core module
    'subprocess':None,# Core module
    'zipfile':None,  # Core module
    'tempfile':None, # Core module
    'shutil':None,   # Core module
    'sqlite3':None,  # Core module
    'psutil': 'psutil',
    'atexit': None   # Core module

}
# --- End Automatic Package Installation & Script Running ---


# --- Database Operations ---
DB_LOCK = threading.Lock() 

def save_user_file(user_id, file_name, file_type='py'):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR REPLACE INTO user_files (user_id, file_name, file_type) VALUES (?, ?, ?)',
                      (user_id, file_name, file_type))
            conn.commit()
            if user_id not in user_files: user_files[user_id] = []
            user_files[user_id] = [(fn, ft) for fn, ft in user_files[user_id] if fn != file_name]
            user_files[user_id].append((file_name, file_type))
            logger.info(f"Saved file '{file_name}' ({file_type}) for user {user_id}")
        except sqlite3.Error as e: logger.error(f"❌ SQLite error saving file for user {user_id}, {file_name}: {e}")
        except Exception as e: logger.error(f"❌ Unexpected error saving file for {user_id}, {file_name}: {e}", exc_info=True)
        finally: conn.close()

def remove_user_file_db(user_id, file_name):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('DELETE FROM user_files WHERE user_id = ? AND file_name = ?', (user_id, file_name))
            conn.commit()
            if user_id in user_files:
                user_files[user_id] = [f for f in user_files[user_id] if f[0] != file_name]
                if not user_files[user_id]: del user_files[user_id]
            logger.info(f"Removed file '{file_name}' for user {user_id} from DB")
        except sqlite3.Error as e: logger.error(f"❌ SQLite error removing file for {user_id}, {file_name}: {e}")
        except Exception as e: logger.error(f"❌ Unexpected error removing file for {user_id}, {file_name}: {e}", exc_info=True)
        finally: conn.close()

def add_active_user(user_id):
    active_users.add(user_id) 
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR IGNORE INTO active_users (user_id) VALUES (?)', (user_id,))
            conn.commit()
            logger.info(f"Added/Confirmed active user {user_id} in DB")
        except sqlite3.Error as e: logger.error(f"❌ SQLite error adding active user {user_id}: {e}")
        except Exception as e: logger.error(f"❌ Unexpected error adding active user {user_id}: {e}", exc_info=True)
        finally: conn.close()

def save_subscription(user_id, expiry):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            expiry_str = expiry.isoformat()
            c.execute('INSERT OR REPLACE INTO subscriptions (user_id, expiry) VALUES (?, ?)', (user_id, expiry_str))
            conn.commit()
            user_subscriptions[user_id] = {'expiry': expiry}
            logger.info(f"Saved subscription for {user_id}, expiry {expiry_str}")
        except sqlite3.Error as e: logger.error(f"❌ SQLite error saving subscription for {user_id}: {e}")
        except Exception as e: logger.error(f"❌ Unexpected error saving subscription for {user_id}: {e}", exc_info=True)
        finally: conn.close()

def remove_subscription_db(user_id):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('DELETE FROM subscriptions WHERE user_id = ?', (user_id,))
            conn.commit()
            if user_id in user_subscriptions: del user_subscriptions[user_id]
            logger.info(f"Removed subscription for {user_id} from DB")
        except sqlite3.Error as e: logger.error(f"❌ SQLite error removing subscription for {user_id}: {e}")
        except Exception as e: logger.error(f"❌ Unexpected error removing subscription for {user_id}: {e}", exc_info=True)
        finally: conn.close()

def add_admin_db(admin_id):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (admin_id,))
            conn.commit()
            admin_ids.add(admin_id) 
            logger.info(f"Added admin {admin_id} to DB")
        except sqlite3.Error as e: logger.error(f"❌ SQLite error adding admin {admin_id}: {e}")
        except Exception as e: logger.error(f"❌ Unexpected error adding admin {admin_id}: {e}", exc_info=True)
        finally: conn.close()

def remove_admin_db(admin_id):
    if admin_id == OWNER_ID:
        logger.warning("Attempted to remove OWNER_ID from admins.")
        return False 
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        removed = False
        try:
            c.execute('SELECT 1 FROM admins WHERE user_id = ?', (admin_id,))
            if c.fetchone():
                c.execute('DELETE FROM admins WHERE user_id = ?', (admin_id,))
                conn.commit()
                removed = c.rowcount > 0 
                if removed: admin_ids.discard(admin_id); logger.info(f"Removed admin {admin_id} from DB")
                else: logger.warning(f"Admin {admin_id} found but delete affected 0 rows.")
            else:
                logger.warning(f"Admin {admin_id} not found in DB.")
                admin_ids.discard(admin_id)
            return removed
        except sqlite3.Error as e: logger.error(f"❌ SQLite error removing admin {admin_id}: {e}"); return False
        except Exception as e: logger.error(f"❌ Unexpected error removing admin {admin_id}: {e}", exc_info=True); return False
        finally: conn.close()
# --- End Database Operations ---

# --- Menu creation (Inline and ReplyKeyboards) ---
def create_main_menu_inline(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton('📢 Updates Channel', url=UPDATE_CHANNEL),
        types.InlineKeyboardButton('📤 Upload File', callback_data='upload'),
        types.InlineKeyboardButton('📂 Check Files', callback_data='check_files'),
        types.InlineKeyboardButton('⚡ Bot Speed', callback_data='speed'),
        types.InlineKeyboardButton('📞 Contact Owner', url=f'https://t.me/{YOUR_USERNAME.replace("@", "")}')
    ]

    if user_id in admin_ids:
        admin_buttons = [
            types.InlineKeyboardButton('💳 Subscriptions', callback_data='subscription'), #0
            types.InlineKeyboardButton('📊 Statistics', callback_data='stats'), #1
            types.InlineKeyboardButton('🔒 Lock Bot' if not bot_locked else '🔓 Unlock Bot', #2
                                     callback_data='lock_bot' if not bot_locked else 'unlock_bot'),
            types.InlineKeyboardButton('📢 Broadcast', callback_data='broadcast'), #3
            types.InlineKeyboardButton('👑 Admin Panel', callback_data='admin_panel'), #4
            types.InlineKeyboardButton('🟢 Run All User Scripts', callback_data='run_all_scripts') #5
        ]
        markup.add(buttons[0]) # Updates
        markup.add(buttons[1], buttons[2]) # Upload, Check Files
        markup.add(buttons[3], admin_buttons[0]) # Speed, Subscriptions
        markup.add(admin_buttons[1], admin_buttons[3]) # Stats, Broadcast
        markup.add(admin_buttons[2], admin_buttons[5]) # Lock Bot, Run All Scripts
        markup.add(admin_buttons[4]) # Admin Panel
        markup.add(buttons[4]) # Contact
    else:
        markup.add(buttons[0])
        markup.add(buttons[1], buttons[2])
        markup.add(buttons[3])
        markup.add(types.InlineKeyboardButton('📊 Statistics', callback_data='stats')) # Allow non-admins to see stats too
        markup.add(buttons[4])
    return markup

def create_reply_keyboard_main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    layout_to_use = ADMIN_COMMAND_BUTTONS_LAYOUT_USER_SPEC if user_id in admin_ids else COMMAND_BUTTONS_LAYOUT_USER_SPEC
    for row_buttons_text in layout_to_use:
        markup.add(*[types.KeyboardButton(text) for text in row_buttons_text])
    return markup

def create_control_buttons(script_owner_id, file_name, is_running=True): # Parameter renamed
    markup = types.InlineKeyboardMarkup(row_width=2)
    # Callbacks use script_owner_id
    if is_running:
        markup.row(
            types.InlineKeyboardButton("🔴 Stop", callback_data=f'stop_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("🔄 Restart", callback_data=f'restart_{script_owner_id}_{file_name}')
        )
        markup.row(
            types.InlineKeyboardButton("🗑️ Delete", callback_data=f'delete_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("📜 Logs", callback_data=f'logs_{script_owner_id}_{file_name}')
        )
    else:
        markup.row(
            types.InlineKeyboardButton("🟢 Start", callback_data=f'start_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("🗑️ Delete", callback_data=f'delete_{script_owner_id}_{file_name}')
        )
        markup.row(
            types.InlineKeyboardButton("📜 View Logs", callback_data=f'logs_{script_owner_id}_{file_name}')
        )
    markup.row(
        types.InlineKeyboardButton("📥 Download", callback_data=f'download_{script_owner_id}_{file_name}')
    )
    markup.add(types.InlineKeyboardButton("🔙 Back to Files", callback_data='check_files'))
    return markup

def create_admin_panel():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton('➕ Add Admin', callback_data='add_admin'),
        types.InlineKeyboardButton('➖ Remove Admin', callback_data='remove_admin')
    )
    markup.row(types.InlineKeyboardButton('📋 List Admins', callback_data='list_admins'))
    markup.row(types.InlineKeyboardButton('👥 All Users', callback_data='all_users'))
    markup.row(types.InlineKeyboardButton('📂 All Files', callback_data='all_files'))
    markup.row(types.InlineKeyboardButton(
        f"💰 Free Mode: {'ON' if FREE_MODE else 'OFF'}", callback_data='free_mode'))
    markup.row(types.InlineKeyboardButton('🔙 Back to Main', callback_data='back_to_main'))
    return markup

def create_subscription_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton('➕ Add Subscription', callback_data='add_subscription'),
        types.InlineKeyboardButton('➖ Remove Subscription', callback_data='remove_subscription')
    )
    markup.row(types.InlineKeyboardButton('🔍 Check Subscription', callback_data='check_subscription'))
    markup.row(types.InlineKeyboardButton('🔙 Back to Main', callback_data='back_to_main'))
    return markup
# --- End Menu Creation ---


# ==================== UPLOAD SCAN + AUTO INSTALL ====================
NODE_BUILTINS = {
    "assert", "async_hooks", "buffer", "child_process", "cluster", "console",
    "constants", "crypto", "dgram", "diagnostics_channel", "dns", "domain",
    "events", "fs", "http", "http2", "https", "inspector", "module", "net",
    "os", "path", "perf_hooks", "process", "punycode", "querystring", "readline",
    "repl", "stream", "string_decoder", "timers", "tls", "trace_events", "tty",
    "url", "util", "v8", "vm", "wasi", "worker_threads", "zlib",
}

SAFETY_PATTERNS = [
    (r"bash\s+-i|/dev/tcp/|\bnc\s+-e\s", "reverse shell"),
    (r"(curl|wget)[^\n|]{0,80}\|\s*(ba)?sh\b", "pipes a download into a shell"),
    (r"exec\s*\(\s*base64|eval\s*\(\s*compile\s*\(\s*base64|marshal\.loads", "runs obfuscated code"),
    (r"/etc/shadow|id_rsa|\.ssh/authorized_keys|\.aws/credentials|wallet\.dat", "reads keys or credentials"),
    (r"stratum\+tcp|xmrig|minerd", "crypto miner"),
    (r"rm\s+-rf\s+/(\s|$)|shutil\.rmtree\s*\(\s*['\"]/", "destroys the filesystem"),
    (r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", "fork bomb"),
    (r"crontab\s+-|/etc/cron\.|>>\s*~?/?\.bashrc|/etc/systemd/system/", "installs persistence"),
    (r"chmod\s+777\s+/|/etc/sudoers", "privilege tampering"),
]


def scan_file_safety(file_path):
    """File ko padh ke harmful patterns dhoondta hai. Findings ki list deta hai."""
    try:
        text = open(file_path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return []
    findings = []
    name = os.path.basename(file_path)
    for pattern, reason in SAFETY_PATTERNS:
        match = re.search(pattern, text)
        if match:
            line = text.count("\n", 0, match.start()) + 1
            findings.append(f"`{name}:{line}` — {reason}")
    return findings


def _python_imports(file_path):
    import ast
    try:
        tree = ast.parse(open(file_path, encoding="utf-8", errors="ignore").read())
    except Exception:
        return set()
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module.split(".")[0])
    return modules


def _js_requires(file_path):
    try:
        text = open(file_path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return set()
    modules = set()
    pattern = re.compile(r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)|from\s+['"]([^'"]+)['"]|import\s+['"]([^'"]+)['"]""")
    for match in pattern.finditer(text):
        spec = next((g for g in match.groups() if g), "")
        if not spec or spec.startswith((".", "/", "node:")):
            continue
        parts = spec.split("/")
        name = "/".join(parts[:2]) if spec.startswith("@") else parts[0]
        if name not in NODE_BUILTINS:
            modules.add(name)
    return modules


def _missing_python_modules(file_path, user_folder):
    import importlib.util
    stdlib = set(getattr(sys, "stdlib_module_names", set()))
    local = set()
    try:
        local = {os.path.splitext(f)[0] for f in os.listdir(user_folder)}
    except OSError:
        pass
    missing = []
    for module in sorted(_python_imports(file_path)):
        if not module or module.startswith("_") or module in stdlib or module in local:
            continue
        try:
            if importlib.util.find_spec(module) is not None:
                continue
        except (ImportError, ValueError, AttributeError):
            pass
        missing.append(module)
    return missing


def prepare_upload(file_path, file_name, message, user_folder):
    """Upload hote hi: safety scan, phir missing modules install, phir summary."""
    lower = file_name.lower()
    findings = scan_file_safety(file_path)

    if findings:
        report = "\n".join(f"- {f}" for f in findings[:8])
        bot.reply_to(message, f"⚠️ *Scan warnings* for `{file_name}`:\n{report}", parse_mode='Markdown')
        try:
            bot.send_message(OWNER_ID, f"⚠️ Risky upload `{file_name}` from `{message.from_user.id}`:\n{report}", parse_mode='Markdown')
        except Exception:
            pass

    installed, failed = [], []
    if lower.endswith(".py"):
        missing = _missing_python_modules(file_path, user_folder)
        if missing:
            bot.reply_to(message, f"📦 Found {len(missing)} missing module(s): `{', '.join(missing)}`\nInstalling...", parse_mode='Markdown')
        for module in missing:
            if attempt_install_pip(module, message):
                installed.append(module)
            else:
                failed.append(module)
    elif lower.endswith(".js"):
        missing = sorted(_js_requires(file_path))
        if missing:
            bot.reply_to(message, f"📦 Found {len(missing)} Node package(s): `{', '.join(missing)}`\nInstalling...", parse_mode='Markdown')
        for module in missing:
            if attempt_install_npm(module, user_folder, message):
                installed.append(module)
            else:
                failed.append(module)

    if lower.endswith((".py", ".js")):
        parts = [f"🛡 Scan: {'⚠️ ' + str(len(findings)) + ' warning(s)' if findings else 'clean'}"]
        if installed:
            parts.append(f"📦 Installed: {', '.join(installed)}")
        if failed:
            parts.append(f"❌ Failed: {', '.join(failed)}")
        if not installed and not failed:
            parts.append("📦 All modules present")
        bot.reply_to(message, f"✅ `{file_name}` ready · " + " · ".join(parts), parse_mode='Markdown')


def _prepare_then_run(runner, file_path, script_owner_id, user_folder, file_name, message):
    try:
        prepare_upload(file_path, file_name, message, user_folder)
    except Exception as e:
        logger.error(f"❌ Prepare step failed for {file_name}: {e}", exc_info=True)
    runner(file_path, script_owner_id, user_folder, file_name, message)
# ==================== END UPLOAD SCAN + AUTO INSTALL ====================


# --- File Handling ---
def handle_zip_file(downloaded_file_content, file_name_zip, message):
    user_id = message.from_user.id
    # chat_id = message.chat.id # script_owner_id (user_id here) will be used for script key context
    user_folder = get_user_folder(user_id)
    temp_dir = None 
    try:
        temp_dir = tempfile.mkdtemp(prefix=f"user_{user_id}_zip_")
        logger.info(f"Temp dir for zip: {temp_dir}")
        zip_path = os.path.join(temp_dir, file_name_zip)
        with open(zip_path, 'wb') as new_file: new_file.write(downloaded_file_content)
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for member in zip_ref.infolist():
                member_path = os.path.abspath(os.path.join(temp_dir, member.filename))
                if not member_path.startswith(os.path.abspath(temp_dir)):
                    raise zipfile.BadZipFile(f"Zip has unsafe path: {member.filename}")
            zip_ref.extractall(temp_dir)
            logger.info(f"Extracted zip to {temp_dir}")

        extracted_items = os.listdir(temp_dir)
        py_files = [f for f in extracted_items if f.endswith('.py')]
        js_files = [f for f in extracted_items if f.endswith('.js')]
        req_file = 'requirements.txt' if 'requirements.txt' in extracted_items else None
        pkg_json = 'package.json' if 'package.json' in extracted_items else None

        if req_file:
            req_path = os.path.join(temp_dir, req_file)
            logger.info(f"requirements.txt found, installing: {req_path}")
            bot.reply_to(message, f"🔄 Installing Python deps from `{req_file}`...")
            try:
                command = [sys.executable, '-m', 'pip', 'install', '-r', req_path]
                result = subprocess.run(command, capture_output=True, text=True, check=True, encoding='utf-8', errors='ignore')
                logger.info(f"pip install from requirements.txt OK. Output:\n{result.stdout}")
                bot.reply_to(message, f"✅ Python deps from `{req_file}` installed.")
            except subprocess.CalledProcessError as e:
                error_msg = f"❌ Failed to install Python deps from `{req_file}`.\nLog:\n```\n{e.stderr or e.stdout}\n```"
                logger.error(error_msg)
                if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
                bot.reply_to(message, error_msg, parse_mode='Markdown'); return
            except Exception as e:
                 error_msg = f"❌ Unexpected error installing Python deps: {e}"
                 logger.error(error_msg, exc_info=True); bot.reply_to(message, error_msg); return

        if pkg_json:
            logger.info(f"package.json found, npm install in: {temp_dir}")
            bot.reply_to(message, f"🔄 Installing Node deps from `{pkg_json}`...")
            try:
                command = ['npm', 'install']
                result = subprocess.run(command, capture_output=True, text=True, check=True, cwd=temp_dir, encoding='utf-8', errors='ignore')
                logger.info(f"npm install OK. Output:\n{result.stdout}")
                bot.reply_to(message, f"✅ Node deps from `{pkg_json}` installed.")
            except FileNotFoundError:
                bot.reply_to(message, "❌ 'npm' not found. Cannot install Node deps."); return 
            except subprocess.CalledProcessError as e:
                error_msg = f"❌ Failed to install Node deps from `{pkg_json}`.\nLog:\n```\n{e.stderr or e.stdout}\n```"
                logger.error(error_msg)
                if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
                bot.reply_to(message, error_msg, parse_mode='Markdown'); return
            except Exception as e:
                 error_msg = f"❌ Unexpected error installing Node deps: {e}"
                 logger.error(error_msg, exc_info=True); bot.reply_to(message, error_msg); return

        main_script_name = None; file_type = None
        preferred_py = ['main.py', 'bot.py', 'app.py']; preferred_js = ['index.js', 'main.js', 'bot.js', 'app.js']
        for p in preferred_py:
            if p in py_files: main_script_name = p; file_type = 'py'; break
        if not main_script_name:
             for p in preferred_js:
                 if p in js_files: main_script_name = p; file_type = 'js'; break
        if not main_script_name:
            if py_files: main_script_name = py_files[0]; file_type = 'py'
            elif js_files: main_script_name = js_files[0]; file_type = 'js'
        if not main_script_name:
            bot.reply_to(message, "❌ No `.py` or `.js` script found in archive!"); return

        logger.info(f"Moving extracted files from {temp_dir} to {user_folder}")
        moved_count = 0
        for item_name in os.listdir(temp_dir):
            src_path = os.path.join(temp_dir, item_name)
            dest_path = os.path.join(user_folder, item_name)
            if os.path.isdir(dest_path): shutil.rmtree(dest_path)
            elif os.path.exists(dest_path): os.remove(dest_path)
            shutil.move(src_path, dest_path); moved_count +=1
        logger.info(f"Moved {moved_count} items to {user_folder}")

        save_user_file(user_id, main_script_name, file_type)
        logger.info(f"Saved main script '{main_script_name}' ({file_type}) for {user_id} from zip.")
        main_script_path = os.path.join(user_folder, main_script_name)
        bot.reply_to(message, f"✅ Files extracted. Starting main script: `{main_script_name}`...", parse_mode='Markdown')

        # Use user_id as script_owner_id for script key context
        if file_type == 'py':
             threading.Thread(target=run_script, args=(main_script_path, user_id, user_folder, main_script_name, message)).start()
        elif file_type == 'js':
             threading.Thread(target=run_js_script, args=(main_script_path, user_id, user_folder, main_script_name, message)).start()

    except zipfile.BadZipFile as e:
        logger.error(f"Bad zip file from {user_id}: {e}")
        bot.reply_to(message, f"❌ Error: Invalid/corrupted ZIP. {e}")
    except Exception as e:
        logger.error(f"❌ Error processing zip for {user_id}: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Error processing zip: {str(e)}")
    finally:
        if temp_dir and os.path.exists(temp_dir):
            try: shutil.rmtree(temp_dir); logger.info(f"Cleaned temp dir: {temp_dir}")
            except Exception as e: logger.error(f"Failed to clean temp dir {temp_dir}: {e}", exc_info=True)

def handle_js_file(file_path, script_owner_id, user_folder, file_name, message):
    try:
        save_user_file(script_owner_id, file_name, 'js')
        threading.Thread(target=_prepare_then_run, args=(run_js_script, file_path, script_owner_id, user_folder, file_name, message)).start()
    except Exception as e:
        logger.error(f"❌ Error processing JS file {file_name} for {script_owner_id}: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Error processing JS file: {str(e)}")

def handle_py_file(file_path, script_owner_id, user_folder, file_name, message):
    try:
        save_user_file(script_owner_id, file_name, 'py')
        threading.Thread(target=_prepare_then_run, args=(run_script, file_path, script_owner_id, user_folder, file_name, message)).start()
    except Exception as e:
        logger.error(f"❌ Error processing Python file {file_name} for {script_owner_id}: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Error processing Python file: {str(e)}")
# --- End File Handling ---


# --- Logic Functions (called by commands and text handlers) ---
def _logic_send_welcome(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    user_name = message.from_user.first_name
    user_username = message.from_user.username

    logger.info(f"Welcome request from user_id: {user_id}, username: @{user_username}")

    if bot_locked and user_id not in admin_ids:
        bot.send_message(chat_id, "⚠️ Bot locked by admin. Try later.")
        return

    user_bio = "Could not fetch bio"; photo_file_id = None
    try: user_bio = bot.get_chat(user_id).bio or "No bio"
    except Exception: pass
    try:
        user_profile_photos = bot.get_user_profile_photos(user_id, limit=1)
        if user_profile_photos.photos: photo_file_id = user_profile_photos.photos[0][-1].file_id
    except Exception: pass

    if user_id not in active_users:
        add_active_user(user_id)
        try:
            owner_notification = (f"🎉 New user!\n👤 Name: {user_name}\n✳️ User: @{user_username or 'N/A'}\n"
                                  f"🆔 ID: `{user_id}`\n📝 Bio: {user_bio}")
            bot.send_message(OWNER_ID, owner_notification, parse_mode='Markdown')
            if photo_file_id: bot.send_photo(OWNER_ID, photo_file_id, caption=f"Pic of new user {user_id}")
        except Exception as e: logger.error(f"⚠️ Failed to notify owner about new user {user_id}: {e}")

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
    expiry_info = ""
    if user_id == OWNER_ID: user_status = "👑 Owner"
    elif user_id in admin_ids: user_status = "🛡️ Admin"
    elif user_id in user_subscriptions:
        expiry_date = user_subscriptions[user_id].get('expiry')
        if expiry_date and expiry_date > datetime.now():
            user_status = "⭐ Premium"; days_left = (expiry_date - datetime.now()).days
            expiry_info = f"\n⏳ Subscription expires in: {days_left} days"
        else: user_status = "🆓 Free User (Expired Sub)"; remove_subscription_db(user_id) # Clean up expired
    else: user_status = "🆓 Free User"

    welcome_msg_text = (f"〽️ Welcome, {user_name}!\n\n🆔 Your User ID: `{user_id}`\n"
                        f"✳️ Username: `@{user_username or 'Not set'}`\n"
                        f"🔰 Your Status: {user_status}{expiry_info}\n"
                        f"📁 Files Uploaded: {current_files} / (200)"
                        f"🤖 Host & run Python (`.py`) or JS (`.js`) scripts.\n"
                        f"   Upload single scripts or `.zip` archives.\n\n"
                        f"👇 Use buttons or type commands.")
    main_reply_markup = create_reply_keyboard_main_menu(user_id)
    try:
        if photo_file_id: bot.send_photo(chat_id, photo_file_id)
        bot.send_message(chat_id, welcome_msg_text, reply_markup=main_reply_markup, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error sending welcome to {user_id}: {e}", exc_info=True)
        try: bot.send_message(chat_id, welcome_msg_text, reply_markup=main_reply_markup, parse_mode='Markdown') # Fallback without photo
        except Exception as fallback_e: logger.error(f"Fallback send_message failed for {user_id}: {fallback_e}")

def _logic_updates_channel(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton('📢 Updates Channel', url=UPDATE_CHANNEL))
    bot.reply_to(message, "Visit our Updates Channel:", reply_markup=markup)

def _logic_upload_file(message):
    user_id = message.from_user.id
    if bot_locked and user_id not in admin_ids:
        bot.reply_to(message, "⚠️ Bot locked by admin, cannot accept files.")
        return

    # Removed free_mode check, relies on get_user_file_limit and FREE_USER_LIMIT
    # Users need to be admin or subscribed to upload if FREE_USER_LIMIT is 0
    # For now, FREE_USER_LIMIT > 0, so free users can upload up to that limit.
    # If we want to restrict free users entirely, set FREE_USER_LIMIT to 0.
    # For this implementation, free users get FREE_USER_LIMIT.

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
        bot.reply_to(message, f"⚠️ File limit ({current_files}/{limit_str}) reached. Delete files first.")
        return
    bot.reply_to(message, "📤 Send your Python (`.py`), JS (`.js`), or ZIP (`.zip`) file.")

def _logic_check_files(message):
    user_id = message.from_user.id
    # chat_id = message.chat.id # user_id will be used as script_owner_id for buttons
    user_files_list = user_files.get(user_id, [])
    if not user_files_list:
        bot.reply_to(message, "📂 Your files:\n\n(No files uploaded yet)")
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    for file_name, file_type in sorted(user_files_list):
        is_running = is_bot_running(user_id, file_name) # Use user_id for checking status
        status_icon = "🟢 Running" if is_running else "🔴 Stopped"
        btn_text = f"{file_name} ({file_type}) - {status_icon}"
        # Callback data includes user_id as script_owner_id
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f'file_{user_id}_{file_name}'))
    bot.reply_to(message, "📂 Your files:\nClick to manage.", reply_markup=markup, parse_mode='Markdown')

def _logic_bot_speed(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    start_time_ping = time.time()
    wait_msg = bot.reply_to(message, "🏃 Testing speed...")
    try:
        bot.send_chat_action(chat_id, 'typing')
        response_time = round((time.time() - start_time_ping) * 1000, 2)
        status = "🔓 Unlocked" if not bot_locked else "🔒 Locked"
        # mode = "💰 Free Mode: ON" if free_mode else "💸 Free Mode: OFF" # Removed free_mode
        if user_id == OWNER_ID: user_level = "👑 Owner"
        elif user_id in admin_ids: user_level = "🛡️ Admin"
        elif user_id in user_subscriptions and user_subscriptions[user_id].get('expiry', datetime.min) > datetime.now(): user_level = "⭐ Premium"
        else: user_level = "🆓 Free User"
        speed_msg = (f"⚡ Bot Speed & Status:\n\n⏱️ API Response Time: {response_time} ms\n"
                     f"🚦 Bot Status: {status}\n"
                     # f"模式 Mode: {mode}\n" # Removed
                     f"👤 Your Level: {user_level}")
        bot.edit_message_text(speed_msg, chat_id, wait_msg.message_id)
    except Exception as e:
        logger.error(f"Error during speed test (cmd): {e}", exc_info=True)
        bot.edit_message_text("❌ Error during speed test.", chat_id, wait_msg.message_id)

def _logic_contact_owner(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton('📞 Contact Owner', url=f'https://t.me/{YOUR_USERNAME.replace("@", "")}'))
    bot.reply_to(message, "Click to contact Owner:", reply_markup=markup)

# --- Admin Logic Functions ---
def _logic_subscriptions_panel(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ Admin permissions required.")
        return
    bot.reply_to(message, "💳 Subscription Management\nUse inline buttons from /start or admin command menu.", reply_markup=create_subscription_menu())

def _logic_statistics(message):
    # No admin check here, allow all users but show admin-specific info if admin
    user_id = message.from_user.id
    total_users = len(active_users)
    total_files_records = sum(len(files) for files in user_files.values())

    running_bots_count = 0
    user_running_bots = 0

    for script_key_iter, script_info_iter in list(bot_scripts.items()):
        s_owner_id, _ = script_key_iter.split('_', 1) # Extract owner_id from key
        if is_bot_running(int(s_owner_id), script_info_iter['file_name']):
            running_bots_count += 1
            if int(s_owner_id) == user_id:
                user_running_bots +=1

    stats_msg_base = (f"📊 Bot Statistics:\n\n"
                      f"👥 Total Users: {total_users}\n"
                      f"📂 Total File Records: {total_files_records}\n"
                      f"🟢 Total Active Bots: {running_bots_count}\n")

    if user_id in admin_ids:
        stats_msg_admin = (f"🔒 Bot Status: {'🔴 Locked' if bot_locked else '🟢 Unlocked'}\n"
                           # f"💰 Free Mode: {'✅ ON' if free_mode else '❌ OFF'}\n" # Removed
                           f"🤖 Your Running Bots: {user_running_bots}")
        stats_msg = stats_msg_base + stats_msg_admin
    else:
        stats_msg = stats_msg_base + f"🤖 Your Running Bots: {user_running_bots}"

    bot.reply_to(message, stats_msg)


def _logic_broadcast_init(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ Admin permissions required.")
        return
    msg = bot.reply_to(message, "📢 Send message to broadcast to all active users.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_broadcast_message)

def _logic_toggle_lock_bot(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ Admin permissions required.")
        return
    global bot_locked
    bot_locked = not bot_locked
    status = "locked" if bot_locked else "unlocked"
    logger.warning(f"Bot {status} by Admin {message.from_user.id} via command/button.")
    bot.reply_to(message, f"🔒 Bot has been {status}.")

# def _logic_toggle_free_mode(message): # Removed
#     pass

def _logic_admin_panel(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "⚠️ Admin permissions required.")
        return
    bot.reply_to(message, "👑 Admin Panel\nManage admins. Use inline buttons from /start or admin menu.",
                 reply_markup=create_admin_panel())

def _logic_run_all_scripts(message_or_call):
    if isinstance(message_or_call, telebot.types.Message):
        admin_user_id = message_or_call.from_user.id
        admin_chat_id = message_or_call.chat.id
        reply_func = lambda text, **kwargs: bot.reply_to(message_or_call, text, **kwargs)
        admin_message_obj_for_script_runner = message_or_call
    elif isinstance(message_or_call, telebot.types.CallbackQuery):
        admin_user_id = message_or_call.from_user.id
        admin_chat_id = message_or_call.message.chat.id
        bot.answer_callback_query(message_or_call.id)
        reply_func = lambda text, **kwargs: bot.send_message(admin_chat_id, text, **kwargs)
        admin_message_obj_for_script_runner = message_or_call.message 
    else:
        logger.error("Invalid argument for _logic_run_all_scripts")
        return

    if admin_user_id not in admin_ids:
        reply_func("⚠️ Admin permissions required.")
        return

    reply_func("⏳ Starting process to run all user scripts. This may take a while...")
    logger.info(f"Admin {admin_user_id} initiated 'run all scripts' from chat {admin_chat_id}.")

    started_count = 0; attempted_users = 0; skipped_files = 0; error_files_details = []

    # Use a copy of user_files keys and values to avoid modification issues during iteration
    all_user_files_snapshot = dict(user_files)

    for target_user_id, files_for_user in all_user_files_snapshot.items():
        if not files_for_user: continue
        attempted_users += 1
        logger.info(f"Processing scripts for user {target_user_id}...")
        user_folder = get_user_folder(target_user_id)

        for file_name, file_type in files_for_user:
            # script_owner_id for key context is target_user_id
            if not is_bot_running(target_user_id, file_name):
                file_path = os.path.join(user_folder, file_name)
                if os.path.exists(file_path):
                    logger.info(f"Admin {admin_user_id} attempting to start '{file_name}' ({file_type}) for user {target_user_id}.")
                    try:
                        if file_type == 'py':
                            threading.Thread(target=run_script, args=(file_path, target_user_id, user_folder, file_name, admin_message_obj_for_script_runner)).start()
                            started_count += 1
                        elif file_type == 'js':
                            threading.Thread(target=run_js_script, args=(file_path, target_user_id, user_folder, file_name, admin_message_obj_for_script_runner)).start()
                            started_count += 1
                        else:
                            logger.warning(f"Unknown file type '{file_type}' for {file_name} (user {target_user_id}). Skipping.")
                            error_files_details.append(f"`{file_name}` (User {target_user_id}) - Unknown type")
                            skipped_files += 1
                        time.sleep(0.7) # Increased delay slightly
                    except Exception as e:
                        logger.error(f"Error queueing start for '{file_name}' (user {target_user_id}): {e}")
                        error_files_details.append(f"`{file_name}` (User {target_user_id}) - Start error")
                        skipped_files += 1
                else:
                    logger.warning(f"File '{file_name}' for user {target_user_id} not found at '{file_path}'. Skipping.")
                    error_files_details.append(f"`{file_name}` (User {target_user_id}) - File not found")
                    skipped_files += 1
            # else: logger.info(f"Script '{file_name}' for user {target_user_id} already running.")

    summary_msg = (f"✅ All Users' Scripts - Processing Complete:\n\n"
                   f"▶️ Attempted to start: {started_count} scripts.\n"
                   f"👥 Users processed: {attempted_users}.\n")
    if skipped_files > 0:
        summary_msg += f"⚠️ Skipped/Error files: {skipped_files}\n"
        if error_files_details:
             summary_msg += "Details (first 5):\n" + "\n".join([f"  - {err}" for err in error_files_details[:5]])
             if len(error_files_details) > 5: summary_msg += "\n  ... and more (check logs)."

    reply_func(summary_msg, parse_mode='Markdown')
    logger.info(f"Run all scripts finished. Admin: {admin_user_id}. Started: {started_count}. Skipped/Errors: {skipped_files}")


# --- Command Handlers & Text Handlers for ReplyKeyboard ---
@bot.message_handler(commands=['start', 'help'])
def command_send_welcome(message): _logic_send_welcome(message)

@bot.message_handler(commands=['status']) # Kept for direct command
def command_show_status(message): _logic_statistics(message) # Changed to call _logic_statistics


BUTTON_TEXT_TO_LOGIC = {
    "📢 Updates Channel": _logic_updates_channel,
    "📤 Upload File": _logic_upload_file,
    "📂 Check Files": _logic_check_files,
    "⚡ Bot Speed": _logic_bot_speed,
    "📞 Contact Owner": _logic_contact_owner,
    "📊 Statistics": _logic_statistics, 
    "💳 Subscriptions": _logic_subscriptions_panel,
    "📢 Broadcast": _logic_broadcast_init,
    "🔒 Lock Bot": _logic_toggle_lock_bot, 
    # "💰 Free Mode": _logic_toggle_free_mode, # Removed
    "🟢 Running All Code": _logic_run_all_scripts, # Added
    "👑 Admin Panel": _logic_admin_panel,
}

# Keyboard labels font me jaate hain, isliye keys bhi wahi shape me rakho
BUTTON_TEXT_TO_LOGIC = {style_text(k): v for k, v in BUTTON_TEXT_TO_LOGIC.items()}

@bot.message_handler(func=lambda message: (message.text or '') in BUTTON_TEXT_TO_LOGIC
                                      or style_text(message.text or '') in BUTTON_TEXT_TO_LOGIC)
def handle_button_text(message):
    logic_func = (BUTTON_TEXT_TO_LOGIC.get(message.text)
                  or BUTTON_TEXT_TO_LOGIC.get(style_text(message.text or '')))
    if logic_func: logic_func(message)
    else: logger.warning(f"Button text '{message.text}' matched but no logic func.")

@bot.message_handler(commands=['updateschannel'])
def command_updates_channel(message): _logic_updates_channel(message)
@bot.message_handler(commands=['uploadfile'])
def command_upload_file(message): _logic_upload_file(message)
@bot.message_handler(commands=['checkfiles'])
def command_check_files(message): _logic_check_files(message)
@bot.message_handler(commands=['botspeed'])
def command_bot_speed(message): _logic_bot_speed(message)
@bot.message_handler(commands=['contactowner'])
def command_contact_owner(message): _logic_contact_owner(message)
@bot.message_handler(commands=['subscriptions'])
def command_subscriptions(message): _logic_subscriptions_panel(message)
@bot.message_handler(commands=['statistics']) # Alias for /status
def command_statistics(message): _logic_statistics(message)
@bot.message_handler(commands=['broadcast'])
def command_broadcast(message): _logic_broadcast_init(message)
@bot.message_handler(commands=['lockbot']) 
def command_lock_bot(message): _logic_toggle_lock_bot(message)
# @bot.message_handler(commands=['freemode']) # Removed
# def command_free_mode(message): _logic_toggle_free_mode(message)
@bot.message_handler(commands=['adminpanel'])
def command_admin_panel(message): _logic_admin_panel(message)
@bot.message_handler(commands=['runningallcode']) # Added
def command_run_all_code(message): _logic_run_all_scripts(message)


@bot.message_handler(commands=['ping'])
def ping(message):
    start_ping_time = time.time() 
    msg = bot.reply_to(message, "Pong!")
    latency = round((time.time() - start_ping_time) * 1000, 2)
    bot.edit_message_text(f"Pong! Latency: {latency} ms", message.chat.id, msg.message_id)


# --- Document (File) Handler ---
@bot.message_handler(content_types=['document'])
def handle_file_upload_doc(message): # Renamed
    user_id = message.from_user.id
    chat_id = message.chat.id # Used for replies, script context uses user_id
    doc = message.document
    logger.info(f"Doc from {user_id}: {doc.file_name} ({doc.mime_type}), Size: {doc.file_size}")

    if bot_locked and user_id not in admin_ids:
        bot.reply_to(message, "⚠️ Bot locked, cannot accept files.")
        return

    # File limit check (relies on FREE_USER_LIMIT being > 0 for free users)
    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
        bot.reply_to(message, f"⚠️ File limit ({current_files}/{limit_str}) reached. Delete files via /checkfiles.")
        return

    file_name = doc.file_name
    if not file_name: bot.reply_to(message, "⚠️ No file name. Ensure file has a name."); return
    file_ext = os.path.splitext(file_name)[1].lower()
    if file_ext not in ['.py', '.js', '.zip']:
        bot.reply_to(message, "⚠️ Unsupported type! Only `.py`, `.js`, `.zip` allowed.")
        return
    max_file_size = 20 * 1024 * 1024 # 20 MB
    if doc.file_size > max_file_size:
        bot.reply_to(message, f"⚠️ File too large (Max: {max_file_size // 1024 // 1024} MB)."); return

    try:
        try:
            bot.forward_message(OWNER_ID, chat_id, message.message_id)
            bot.send_message(OWNER_ID, f"⬆️ File '{file_name}' from {message.from_user.first_name} (`{user_id}`)", parse_mode='Markdown')
        except Exception as e: logger.error(f"Failed to forward uploaded file to OWNER_ID {OWNER_ID}: {e}")

        download_wait_msg = bot.reply_to(message, f"⏳ Downloading `{file_name}`...")
        file_info_tg_doc = bot.get_file(doc.file_id) # Renamed
        downloaded_file_content = bot.download_file(file_info_tg_doc.file_path)
        bot.edit_message_text(f"✅ Downloaded `{file_name}`. Processing...", chat_id, download_wait_msg.message_id)
        logger.info(f"Downloaded {file_name} for user {user_id}")
        user_folder = get_user_folder(user_id)

        if file_ext == '.zip':
            handle_zip_file(downloaded_file_content, file_name, message)
        else:
            file_path = os.path.join(user_folder, file_name)
            with open(file_path, 'wb') as f: f.write(downloaded_file_content)
            logger.info(f"Saved single file to {file_path}")
            # Pass user_id as script_owner_id
            if file_ext == '.js': handle_js_file(file_path, user_id, user_folder, file_name, message)
            elif file_ext == '.py': handle_py_file(file_path, user_id, user_folder, file_name, message)
    except telebot.apihelper.ApiTelegramException as e:
         logger.error(f"Telegram API Error handling file for {user_id}: {e}", exc_info=True)
         if "file is too big" in str(e).lower():
              bot.reply_to(message, f"❌ Telegram API Error: File too large to download (~20MB limit).")
         else: bot.reply_to(message, f"❌ Telegram API Error: {str(e)}. Try later.")
    except Exception as e:
        logger.error(f"❌ General error handling file for {user_id}: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Unexpected error: {str(e)}")
# --- End Document Handler ---


# --- Callback Query Handlers (for Inline Buttons) ---
@bot.callback_query_handler(func=lambda call: True) 
def handle_callbacks(call):
    user_id = call.from_user.id
    data = call.data
    logger.info(f"Callback: User={user_id}, Data='{data}'")

    if bot_locked and user_id not in admin_ids and data not in ['back_to_main', 'speed', 'stats']: # Allow stats
        bot.answer_callback_query(call.id, "⚠️ Bot locked by admin.", show_alert=True)
        return
    try:
        if data == 'upload': upload_callback(call)
        elif data == 'check_files': check_files_callback(call)
        elif data.startswith('file_'): file_control_callback(call)
        elif data.startswith('download_'): download_file_callback(call)
        elif data.startswith('start_'): start_bot_callback(call)
        elif data.startswith('stop_'): stop_bot_callback(call)
        elif data.startswith('restart_'): restart_bot_callback(call)
        elif data.startswith('delete_'): delete_bot_callback(call)
        elif data.startswith('logs_'): logs_bot_callback(call)
        elif data == 'speed': speed_callback(call)
        elif data == 'back_to_main': back_to_main_callback(call)
        elif data.startswith('confirm_broadcast_'): handle_confirm_broadcast(call)
        elif data == 'cancel_broadcast': handle_cancel_broadcast(call)
        # --- Admin Callbacks ---
        elif data == 'subscription': admin_required_callback(call, subscription_management_callback)
        elif data == 'stats': stats_callback(call) # No admin check here, handled in func
        elif data == 'lock_bot': admin_required_callback(call, lock_bot_callback)
        elif data == 'unlock_bot': admin_required_callback(call, unlock_bot_callback)
        # elif data == 'free_mode': admin_required_callback(call, toggle_free_mode_callback) # Removed
        elif data == 'run_all_scripts': admin_required_callback(call, run_all_scripts_callback) # Added
        elif data == 'broadcast': admin_required_callback(call, broadcast_init_callback) 
        elif data == 'admin_panel': admin_required_callback(call, admin_panel_callback)
        elif data == 'add_admin': owner_required_callback(call, add_admin_init_callback) 
        elif data == 'remove_admin': owner_required_callback(call, remove_admin_init_callback) 
        elif data == 'list_admins': admin_required_callback(call, list_admins_callback)
        elif data == 'all_users': admin_required_callback(call, all_users_callback)
        elif data == 'all_files': admin_required_callback(call, all_files_callback)
        elif data == 'free_mode': admin_required_callback(call, toggle_free_mode_callback)
        elif data == 'check_join': check_join_callback(call)
        elif data == 'add_subscription': admin_required_callback(call, add_subscription_init_callback) 
        elif data == 'remove_subscription': admin_required_callback(call, remove_subscription_init_callback) 
        elif data == 'check_subscription': admin_required_callback(call, check_subscription_init_callback) 
        else:
            bot.answer_callback_query(call.id, "Unknown action.")
            logger.warning(f"Unhandled callback data: {data} from user {user_id}")
    except Exception as e:
        logger.error(f"Error handling callback '{data}' for {user_id}: {e}", exc_info=True)
        try: bot.answer_callback_query(call.id, "Error processing request.", show_alert=True)
        except Exception as e_ans: logger.error(f"Failed to answer callback after error: {e_ans}")

def admin_required_callback(call, func_to_run):
    if call.from_user.id not in admin_ids:
        bot.answer_callback_query(call.id, "⚠️ Admin permissions required.", show_alert=True)
        return
    func_to_run(call) 

def owner_required_callback(call, func_to_run):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "⚠️ Owner permissions required.", show_alert=True)
        return
    func_to_run(call)

def upload_callback(call):
    user_id = call.from_user.id
    # Removed free_mode check
    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
        bot.answer_callback_query(call.id, f"⚠️ File limit ({current_files}/{limit_str}) reached.", show_alert=True)
        return
    bot.answer_callback_query(call.id) 
    bot.send_message(call.message.chat.id, "📤 Send your Python (`.py`), JS (`.js`), or ZIP (`.zip`) file.")

def check_files_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id 
    user_files_list = user_files.get(user_id, [])
    if not user_files_list:
        bot.answer_callback_query(call.id, "⚠️ No files uploaded.", show_alert=True)
        try:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔙 Back to Main", callback_data='back_to_main'))
            bot.edit_message_text("📂 Your files:\n\n(No files uploaded)", chat_id, call.message.message_id, reply_markup=markup)
        except Exception as e: logger.error(f"Error editing msg for empty file list: {e}")
        return
    bot.answer_callback_query(call.id) 
    markup = types.InlineKeyboardMarkup(row_width=1) 
    for file_name, file_type in sorted(user_files_list): 
        is_running = is_bot_running(user_id, file_name) # Use user_id for status check
        status_icon = "🟢 Running" if is_running else "🔴 Stopped"
        btn_text = f"{file_name} ({file_type}) - {status_icon}"
        # Callback includes user_id as script_owner_id
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f'file_{user_id}_{file_name}'))
    markup.add(types.InlineKeyboardButton("🔙 Back to Main", callback_data='back_to_main'))
    try:
        bot.edit_message_text("📂 Your files:\nClick to manage.", chat_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
    except telebot.apihelper.ApiTelegramException as e:
         if "message is not modified" in str(e): logger.warning("Msg not modified (files).")
         else: logger.error(f"Error editing msg for file list: {e}")
    except Exception as e: logger.error(f"Unexpected error editing msg for file list: {e}", exc_info=True)

def file_control_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id

        # Allow owner/admin to control any file, or user to control their own
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            logger.warning(f"User {requesting_user_id} tried to access file '{file_name}' of user {script_owner_id} without permission.")
            bot.answer_callback_query(call.id, "⚠️ You can only manage your own files.", show_alert=True)
            check_files_callback(call) # Show their own files
            return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            logger.warning(f"File '{file_name}' not found for user {script_owner_id} during control.")
            bot.answer_callback_query(call.id, "⚠️ File not found.", show_alert=True)
            # If admin was viewing, this might be confusing. For now, just show their own.
            check_files_callback(call) 
            return

        bot.answer_callback_query(call.id) 
        is_running = is_bot_running(script_owner_id, file_name)
        status_text = '🟢 Running' if is_running else '🔴 Stopped'
        file_type = next((f[1] for f in user_files_list if f[0] == file_name), '?') 
        try:
            bot.edit_message_text(
                f"⚙️ Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: {status_text}",
                call.message.chat.id, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_running),
                parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified (controls for {file_name})")
             else: raise 
    except (ValueError, IndexError) as ve:
        logger.error(f"Error parsing file control callback: {ve}. Data: '{call.data}'")
        bot.answer_callback_query(call.id, "Error: Invalid action data.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in file_control_callback for data '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "An error occurred.", show_alert=True)

def start_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id # Where the admin/user gets the reply

        logger.info(f"Start request: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ Permission denied to start this script.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "⚠️ File not found.", show_alert=True); check_files_callback(call); return

        file_type = file_info[1]
        user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name)

        if not os.path.exists(file_path):
            bot.answer_callback_query(call.id, f"⚠️ Error: File `{file_name}` missing! Re-upload.", show_alert=True)
            remove_user_file_db(script_owner_id, file_name); check_files_callback(call); return

        if is_bot_running(script_owner_id, file_name):
            bot.answer_callback_query(call.id, f"⚠️ Script '{file_name}' already running.", show_alert=True)
            try: bot.edit_message_reply_markup(chat_id_for_reply, call.message.message_id, reply_markup=create_control_buttons(script_owner_id, file_name, True))
            except Exception as e: logger.error(f"Error updating buttons (already running): {e}")
            return

        bot.answer_callback_query(call.id, f"⏳ Attempting to start {file_name} for user {script_owner_id}...")

        # Pass call.message as message_obj_for_reply so feedback goes to the person who clicked
        if file_type == 'py':
            threading.Thread(target=run_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        elif file_type == 'js':
            threading.Thread(target=run_js_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        else:
             bot.send_message(chat_id_for_reply, f"❌ Error: Unknown file type '{file_type}' for '{file_name}'."); return 

        time.sleep(1.5) # Give script time to actually start or fail early
        is_now_running = is_bot_running(script_owner_id, file_name) 
        status_text = '🟢 Running' if is_now_running else '🟡 Starting (or failed, check logs/replies)'
        try:
            bot.edit_message_text(
                f"⚙️ Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: {status_text}",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_now_running), parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified after starting {file_name}")
             else: raise
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing start callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid start command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in start_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error starting script.", show_alert=True)
        try: # Attempt to reset buttons to 'stopped' state on error
            _, script_owner_id_err_str, file_name_err = call.data.split('_', 2)
            script_owner_id_err = int(script_owner_id_err_str)
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_control_buttons(script_owner_id_err, file_name_err, False))
        except Exception as e_btn: logger.error(f"Failed to update buttons after start error: {e_btn}")

def download_file_callback(call):
    """File wapas user ko bhejta hai (manage panel ka Download button)."""
    try:
        _, owner_str, file_name = call.data.split('_', 2)
        owner_id = int(owner_str)
        requester = call.from_user.id

        if not (requester == owner_id or requester in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ Permission denied.", show_alert=True); return

        # path traversal band karo
        if os.path.basename(file_name) != file_name or file_name in ("", ".", ".."):
            bot.answer_callback_query(call.id, "⚠️ Invalid file name.", show_alert=True); return

        path = os.path.join(get_user_folder(owner_id), file_name)
        if not os.path.isfile(path):
            bot.answer_callback_query(call.id, "⚠️ File not found on disk.", show_alert=True); return

        bot.answer_callback_query(call.id, "📥 Sending file...")
        with open(path, 'rb') as handle:
            bot.send_document(call.message.chat.id, handle,
                              visible_file_name=file_name,
                              caption=f"📥 {file_name}")
        logger.info(f"Download: owner={owner_id}, file='{file_name}', requester={requester}")
    except Exception as e:
        logger.error(f"Error sending file for download: {e}", exc_info=True)
        try:
            bot.answer_callback_query(call.id, "⚠️ Could not send file.", show_alert=True)
        except Exception:
            pass


def stop_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Stop request: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "⚠️ File not found.", show_alert=True); check_files_callback(call); return

        file_type = file_info[1] 
        script_key = f"{script_owner_id}_{file_name}"

        if not is_bot_running(script_owner_id, file_name): 
            bot.answer_callback_query(call.id, f"⚠️ Script '{file_name}' already stopped.", show_alert=True)
            try:
                 bot.edit_message_text(
                     f"⚙️ Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: 🔴 Stopped",
                     chat_id_for_reply, call.message.message_id,
                     reply_markup=create_control_buttons(script_owner_id, file_name, False), parse_mode='Markdown')
            except Exception as e: logger.error(f"Error updating buttons (already stopped): {e}")
            return

        bot.answer_callback_query(call.id, f"⏳ Stopping {file_name} for user {script_owner_id}...")
        process_info = bot_scripts.get(script_key)
        if process_info:
            kill_process_tree(process_info)
            if script_key in bot_scripts: del bot_scripts[script_key]; logger.info(f"Removed {script_key} from running after stop.")
        else: logger.warning(f"Script {script_key} running by psutil but not in bot_scripts dict.")

        try:
            bot.edit_message_text(
                f"⚙️ Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: 🔴 Stopped",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, False), parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified after stopping {file_name}")
             else: raise
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing stop callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid stop command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in stop_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error stopping script.", show_alert=True)

def restart_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Restart: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "⚠️ File not found.", show_alert=True); check_files_callback(call); return

        file_type = file_info[1]; user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name); script_key = f"{script_owner_id}_{file_name}"

        if not os.path.exists(file_path):
            bot.answer_callback_query(call.id, f"⚠️ Error: File `{file_name}` missing! Re-upload.", show_alert=True)
            remove_user_file_db(script_owner_id, file_name)
            if script_key in bot_scripts: del bot_scripts[script_key]
            check_files_callback(call); return

        bot.answer_callback_query(call.id, f"⏳ Restarting {file_name} for user {script_owner_id}...")
        if is_bot_running(script_owner_id, file_name):
            logger.info(f"Restart: Stopping existing {script_key}...")
            process_info = bot_scripts.get(script_key)
            if process_info: kill_process_tree(process_info)
            if script_key in bot_scripts: del bot_scripts[script_key]
            time.sleep(1.5) 

        logger.info(f"Restart: Starting script {script_key}...")
        if file_type == 'py':
            threading.Thread(target=run_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        elif file_type == 'js':
            threading.Thread(target=run_js_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        else:
             bot.send_message(chat_id_for_reply, f"❌ Unknown type '{file_type}' for '{file_name}'."); return

        time.sleep(1.5) 
        is_now_running = is_bot_running(script_owner_id, file_name) 
        status_text = '🟢 Running' if is_now_running else '🟡 Starting (or failed)'
        try:
            bot.edit_message_text(
                f"⚙️ Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: {status_text}",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_now_running), parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified (restart {file_name})")
             else: raise
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing restart callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid restart command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in restart_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error restarting.", show_alert=True)
        try:
            _, script_owner_id_err_str, file_name_err = call.data.split('_', 2)
            script_owner_id_err = int(script_owner_id_err_str)
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_control_buttons(script_owner_id_err, file_name_err, False))
        except Exception as e_btn: logger.error(f"Failed to update buttons after restart error: {e_btn}")


def delete_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Delete: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "⚠️ File not found.", show_alert=True); check_files_callback(call); return

        bot.answer_callback_query(call.id, f"🗑️ Deleting {file_name} for user {script_owner_id}...")
        script_key = f"{script_owner_id}_{file_name}"
        if is_bot_running(script_owner_id, file_name):
            logger.info(f"Delete: Stopping {script_key}...")
            process_info = bot_scripts.get(script_key)
            if process_info: kill_process_tree(process_info)
            if script_key in bot_scripts: del bot_scripts[script_key]
            time.sleep(0.5) 

        user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name)
        log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        deleted_disk = []
        if os.path.exists(file_path):
            try: os.remove(file_path); deleted_disk.append(file_name); logger.info(f"Deleted file: {file_path}")
            except OSError as e: logger.error(f"Error deleting {file_path}: {e}")
        if os.path.exists(log_path):
            try: os.remove(log_path); deleted_disk.append(os.path.basename(log_path)); logger.info(f"Deleted log: {log_path}")
            except OSError as e: logger.error(f"Error deleting log {log_path}: {e}")

        remove_user_file_db(script_owner_id, file_name)
        deleted_str = ", ".join(f"`{f}`" for f in deleted_disk) if deleted_disk else "associated files"
        try:
            bot.edit_message_text(
                f"🗑️ Record `{file_name}` (User `{script_owner_id}`) and {deleted_str} deleted!",
                chat_id_for_reply, call.message.message_id, reply_markup=None, parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error editing msg after delete: {e}")
            bot.send_message(chat_id_for_reply, f"🗑️ Record `{file_name}` deleted.", parse_mode='Markdown')
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing delete callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid delete command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in delete_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error deleting.", show_alert=True)

def logs_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Logs: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "⚠️ Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "⚠️ File not found.", show_alert=True); check_files_callback(call); return

        user_folder = get_user_folder(script_owner_id)
        log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        if not os.path.exists(log_path):
            bot.answer_callback_query(call.id, f"⚠️ No logs for '{file_name}'.", show_alert=True); return

        bot.answer_callback_query(call.id) 
        try:
            log_content = ""; file_size = os.path.getsize(log_path)
            max_log_kb = 100; max_tg_msg = 4096
            if file_size == 0: log_content = "(Log empty)"
            elif file_size > max_log_kb * 1024:
                 with open(log_path, 'rb') as f: f.seek(-max_log_kb * 1024, os.SEEK_END); log_bytes = f.read()
                 log_content = log_bytes.decode('utf-8', errors='ignore')
                 log_content = f"(Last {max_log_kb} KB)\n...\n" + log_content
            else:
                 with open(log_path, 'r', encoding='utf-8', errors='ignore') as f: log_content = f.read()

            if len(log_content) > max_tg_msg:
                log_content = log_content[-max_tg_msg:]
                first_nl = log_content.find('\n')
                if first_nl != -1: log_content = "...\n" + log_content[first_nl+1:]
                else: log_content = "...\n" + log_content 
            if not log_content.strip(): log_content = "(No visible content)"

            bot.send_message(chat_id_for_reply, f"📜 Logs for `{file_name}` (User `{script_owner_id}`):\n```\n{log_content}\n```", parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error reading/sending log {log_path}: {e}", exc_info=True)
            bot.send_message(chat_id_for_reply, f"❌ Error reading log for `{file_name}`.")
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing logs callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid logs command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in logs_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error fetching logs.", show_alert=True)

def speed_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    start_cb_ping_time = time.time() 
    try:
        bot.edit_message_text("🏃 Testing speed...", chat_id, call.message.message_id)
        bot.send_chat_action(chat_id, 'typing') 
        response_time = round((time.time() - start_cb_ping_time) * 1000, 2)
        status = "🔓 Unlocked" if not bot_locked else "🔒 Locked"
        # mode = "💰 Free Mode: ON" if free_mode else "💸 Free Mode: OFF" # Removed
        if user_id == OWNER_ID: user_level = "👑 Owner"
        elif user_id in admin_ids: user_level = "🛡️ Admin"
        elif user_id in user_subscriptions and user_subscriptions[user_id].get('expiry', datetime.min) > datetime.now(): user_level = "⭐ Premium"
        else: user_level = "🆓 Free User"
        speed_msg = (f"⚡ Bot Speed & Status:\n\n⏱️ API Response Time: {response_time} ms\n"
                     f"🚦 Bot Status: {status}\n"
                     # f"模式 Mode: {mode}\n" # Removed
                     f"👤 Your Level: {user_level}")
        bot.answer_callback_query(call.id) 
        bot.edit_message_text(speed_msg, chat_id, call.message.message_id, reply_markup=create_main_menu_inline(user_id))
    except Exception as e:
         logger.error(f"Error during speed test (cb): {e}", exc_info=True)
         bot.answer_callback_query(call.id, "Error in speed test.", show_alert=True)
         try: bot.edit_message_text("〽️ Main Menu", chat_id, call.message.message_id, reply_markup=create_main_menu_inline(user_id))
         except Exception: pass

def back_to_main_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
    expiry_info = ""
    if user_id == OWNER_ID: user_status = "👑 Owner"
    elif user_id in admin_ids: user_status = "🛡️ Admin"
    elif user_id in user_subscriptions:
        expiry_date = user_subscriptions[user_id].get('expiry')
        if expiry_date and expiry_date > datetime.now():
            user_status = "⭐ Premium"; days_left = (expiry_date - datetime.now()).days
            expiry_info = f"\n⏳ Subscription expires in: {days_left} days"
        else: user_status = "🆓 Free User (Expired Sub)" # Will be cleaned up by welcome if not already
    else: user_status = "🆓 Free User"
    main_menu_text = (f"〽️ Welcome back, {call.from_user.first_name}!\n\n🆔 ID: `{user_id}`\n"
                      f"🔰 Status: {user_status}{expiry_info}\n📁 Files: {current_files} / {limit_str}\n\n"
                      f"👇 Use buttons or type commands.")
    try:
        bot.answer_callback_query(call.id)
        bot.edit_message_text(main_menu_text, chat_id, call.message.message_id,
                              reply_markup=create_main_menu_inline(user_id), parse_mode='Markdown')
    except telebot.apihelper.ApiTelegramException as e:
         if "message is not modified" in str(e): logger.warning("Msg not modified (back_to_main).")
         else: logger.error(f"API error on back_to_main: {e}")
    except Exception as e: logger.error(f"Error handling back_to_main: {e}", exc_info=True)

# --- Admin Callback Implementations (for Inline Buttons) ---
def subscription_management_callback(call):
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text("💳 Subscription Management\nSelect action:",
                              call.message.chat.id, call.message.message_id, reply_markup=create_subscription_menu())
    except Exception as e: logger.error(f"Error showing sub menu: {e}")

def stats_callback(call): # Called by user and admin
    bot.answer_callback_query(call.id)
    # The logic is now inside _logic_statistics which determines what to show based on user_id
    # We need to pass a message-like object to _logic_statistics
    # For callbacks, call.message can be used.
    _logic_statistics(call.message) 
    # To update the inline keyboard after showing stats, we need to edit the message
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id,
                                      reply_markup=create_main_menu_inline(call.from_user.id))
    except Exception as e:
        logger.error(f"Error updating menu after stats_callback: {e}")


def lock_bot_callback(call):
    global bot_locked; bot_locked = True
    logger.warning(f"Bot locked by Admin {call.from_user.id}")
    bot.answer_callback_query(call.id, "🔒 Bot locked.")
    try: bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_main_menu_inline(call.from_user.id))
    except Exception as e: logger.error(f"Error updating menu (lock): {e}")

def unlock_bot_callback(call):
    global bot_locked; bot_locked = False
    logger.warning(f"Bot unlocked by Admin {call.from_user.id}")
    bot.answer_callback_query(call.id, "🔓 Bot unlocked.")
    try: bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_main_menu_inline(call.from_user.id))
    except Exception as e: logger.error(f"Error updating menu (unlock): {e}")

# def toggle_free_mode_callback(call): # Removed
#     pass

def run_all_scripts_callback(call): # Added
    _logic_run_all_scripts(call) # Pass the call object


def broadcast_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "📢 Send message to broadcast.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_broadcast_message)

def process_broadcast_message(message):
    user_id = message.from_user.id
    if user_id not in admin_ids: bot.reply_to(message, "⚠️ Not authorized."); return
    if message.text and message.text.lower() == '/cancel': bot.reply_to(message, "Broadcast cancelled."); return

    broadcast_content = message.text # Can also handle photos, videos etc. if message.content_type is checked
    if not broadcast_content and not (message.photo or message.video or message.document or message.sticker or message.voice or message.audio): # If no text and no other media
         bot.reply_to(message, "⚠️ Cannot broadcast empty message. Send text or media, or /cancel.")
         msg = bot.send_message(message.chat.id, "📢 Send broadcast message or /cancel.")
         bot.register_next_step_handler(msg, process_broadcast_message)
         return

    target_count = len(active_users)
    markup = types.InlineKeyboardMarkup()
    markup.row(types.InlineKeyboardButton("✅ Confirm & Send", callback_data=f"confirm_broadcast_{message.message_id}"),
               types.InlineKeyboardButton("❌ Cancel", callback_data="cancel_broadcast"))

    preview_text = broadcast_content[:1000].strip() if broadcast_content else "(Media message)"
    bot.reply_to(message, f"⚠️ Confirm Broadcast:\n\n```\n{preview_text}\n```\n" 
                          f"To **{target_count}** users. Sure?", reply_markup=markup, parse_mode='Markdown')

def handle_confirm_broadcast(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    if user_id not in admin_ids: bot.answer_callback_query(call.id, "⚠️ Admin only.", show_alert=True); return
    try:
        original_message = call.message.reply_to_message
        if not original_message: raise ValueError("Could not retrieve original message.")

        # Check content type and get content
        broadcast_text = None
        broadcast_photo_id = None
        broadcast_video_id = None
        # Add other types as needed: document, sticker, voice, audio

        if original_message.text:
            broadcast_text = original_message.text
        elif original_message.photo:
            broadcast_photo_id = original_message.photo[-1].file_id # Get highest quality
        elif original_message.video:
            broadcast_video_id = original_message.video.file_id
        # Add more elif for other content types
        else:
            raise ValueError("Message has no text or supported media for broadcast.")

        bot.answer_callback_query(call.id, "🚀 Starting broadcast...")
        bot.edit_message_text(f"📢 Broadcasting to {len(active_users)} users...",
                              chat_id, call.message.message_id, reply_markup=None)
        # Pass all potential content types to execute_broadcast
        thread = threading.Thread(target=execute_broadcast, args=(
            broadcast_text, broadcast_photo_id, broadcast_video_id, 
            original_message.caption if (broadcast_photo_id or broadcast_video_id) else None, # Pass caption
            chat_id))
        thread.start()
    except ValueError as ve: 
        logger.error(f"Error retrieving msg for broadcast confirm: {ve}")
        bot.edit_message_text(f"❌ Error starting broadcast: {ve}", chat_id, call.message.message_id, reply_markup=None)
    except Exception as e:
        logger.error(f"Error in handle_confirm_broadcast: {e}", exc_info=True)
        bot.edit_message_text("❌ Unexpected error during broadcast confirm.", chat_id, call.message.message_id, reply_markup=None)

def handle_cancel_broadcast(call):
    bot.answer_callback_query(call.id, "Broadcast cancelled.")
    bot.delete_message(call.message.chat.id, call.message.message_id)
    # Optionally delete the original message too if call.message.reply_to_message exists
    if call.message.reply_to_message:
        try: bot.delete_message(call.message.chat.id, call.message.reply_to_message.message_id)
        except: pass


def execute_broadcast(broadcast_text, photo_id, video_id, caption, admin_chat_id):
    sent_count = 0; failed_count = 0; blocked_count = 0
    start_exec_time = time.time() 
    users_to_broadcast = list(active_users); total_users = len(users_to_broadcast)
    logger.info(f"Executing broadcast to {total_users} users.")
    batch_size = 25; delay_batches = 1.5

    for i, user_id_bc in enumerate(users_to_broadcast): # Renamed
        try:
            if broadcast_text:
                bot.send_message(user_id_bc, broadcast_text, parse_mode='Markdown')
            elif photo_id:
                bot.send_photo(user_id_bc, photo_id, caption=caption, parse_mode='Markdown' if caption else None)
            elif video_id:
                bot.send_video(user_id_bc, video_id, caption=caption, parse_mode='Markdown' if caption else None)
            # Add other send methods for other types
            sent_count += 1
        except telebot.apihelper.ApiTelegramException as e:
            err_desc = str(e).lower()
            if any(s in err_desc for s in ["bot was blocked", "user is deactivated", "chat not found", "kicked from", "restricted"]): 
                logger.warning(f"Broadcast failed to {user_id_bc}: User blocked/inactive.")
                blocked_count += 1
            elif "flood control" in err_desc or "too many requests" in err_desc:
                retry_after = 5; match = re.search(r"retry after (\d+)", err_desc)
                if match: retry_after = int(match.group(1)) + 1 
                logger.warning(f"Flood control. Sleeping {retry_after}s...")
                time.sleep(retry_after)
                try: # Retry once
                    if broadcast_text: bot.send_message(user_id_bc, broadcast_text, parse_mode='Markdown')
                    elif photo_id: bot.send_photo(user_id_bc, photo_id, caption=caption, parse_mode='Markdown' if caption else None)
                    elif video_id: bot.send_video(user_id_bc, video_id, caption=caption, parse_mode='Markdown' if caption else None)
                    sent_count += 1
                except Exception as e_retry: logger.error(f"Broadcast retry failed to {user_id_bc}: {e_retry}"); failed_count +=1
            else: logger.error(f"Broadcast failed to {user_id_bc}: {e}"); failed_count += 1
        except Exception as e: logger.error(f"Unexpected error broadcasting to {user_id_bc}: {e}"); failed_count += 1

        if (i + 1) % batch_size == 0 and i < total_users - 1:
            logger.info(f"Broadcast batch {i//batch_size + 1} sent. Sleeping {delay_batches}s...")
            time.sleep(delay_batches)
        elif i % 5 == 0: time.sleep(0.2) 

    duration = round(time.time() - start_exec_time, 2)
    result_msg = (f"📢 Broadcast Complete!\n\n✅ Sent: {sent_count}\n❌ Failed: {failed_count}\n"
                  f"🚫 Blocked/Inactive: {blocked_count}\n👥 Targets: {total_users}\n⏱️ Duration: {duration}s")
    logger.info(result_msg)
    try: bot.send_message(admin_chat_id, result_msg)
    except Exception as e: logger.error(f"Failed to send broadcast result to admin {admin_chat_id}: {e}")

def admin_panel_callback(call):
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text("👑 Admin Panel\nManage admins (Owner actions may be restricted).",
                              call.message.chat.id, call.message.message_id, reply_markup=create_admin_panel())
    except Exception as e: logger.error(f"Error showing admin panel: {e}")

def add_admin_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "👑 Enter User ID to promote to Admin.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_add_admin_id)

def process_add_admin_id(message):
    owner_id_check = message.from_user.id 
    if owner_id_check != OWNER_ID: bot.reply_to(message, "⚠️ Owner only."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Admin promotion cancelled."); return
    try:
        new_admin_id = int(message.text.strip())
        if new_admin_id <= 0: raise ValueError("ID must be positive")
        if new_admin_id == OWNER_ID: bot.reply_to(message, "⚠️ Owner is already Owner."); return
        if new_admin_id in admin_ids: bot.reply_to(message, f"⚠️ User `{new_admin_id}` already Admin."); return
        add_admin_db(new_admin_id) 
        logger.warning(f"Admin {new_admin_id} added by Owner {owner_id_check}.")
        bot.reply_to(message, f"✅ User `{new_admin_id}` promoted to Admin.")
        try: bot.send_message(new_admin_id, "🎉 Congrats! You are now an Admin.")
        except Exception as e: logger.error(f"Failed to notify new admin {new_admin_id}: {e}")
    except ValueError:
        bot.reply_to(message, "⚠️ Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "👑 Enter User ID to promote or /cancel.")
        bot.register_next_step_handler(msg, process_add_admin_id)
    except Exception as e: logger.error(f"Error processing add admin: {e}", exc_info=True); bot.reply_to(message, "Error.")

def remove_admin_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "👑 Enter User ID of Admin to remove.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_remove_admin_id)

def process_remove_admin_id(message):
    owner_id_check = message.from_user.id
    if owner_id_check != OWNER_ID: bot.reply_to(message, "⚠️ Owner only."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Admin removal cancelled."); return
    try:
        admin_id_remove = int(message.text.strip()) # Renamed
        if admin_id_remove <= 0: raise ValueError("ID must be positive")
        if admin_id_remove == OWNER_ID: bot.reply_to(message, "⚠️ Owner cannot remove self."); return
        if admin_id_remove not in admin_ids: bot.reply_to(message, f"⚠️ User `{admin_id_remove}` not Admin."); return
        if remove_admin_db(admin_id_remove): 
            logger.warning(f"Admin {admin_id_remove} removed by Owner {owner_id_check}.")
            bot.reply_to(message, f"✅ Admin `{admin_id_remove}` removed.")
            try: bot.send_message(admin_id_remove, "ℹ️ You are no longer an Admin.")
            except Exception as e: logger.error(f"Failed to notify removed admin {admin_id_remove}: {e}")
        else: bot.reply_to(message, f"❌ Failed to remove admin `{admin_id_remove}`. Check logs.")
    except ValueError:
        bot.reply_to(message, "⚠️ Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "👑 Enter Admin ID to remove or /cancel.")
        bot.register_next_step_handler(msg, process_remove_admin_id)
    except Exception as e: logger.error(f"Error processing remove admin: {e}", exc_info=True); bot.reply_to(message, "Error.")

def list_admins_callback(call):
    bot.answer_callback_query(call.id)
    try:
        admin_list_str = "\n".join(f"- `{aid}` {'(Owner)' if aid == OWNER_ID else ''}" for aid in sorted(list(admin_ids)))
        if not admin_list_str: admin_list_str = "(No Owner/Admins configured!)"
        bot.edit_message_text(f"👑 Current Admins:\n\n{admin_list_str}", call.message.chat.id,
                              call.message.message_id, reply_markup=create_admin_panel(), parse_mode='Markdown')
    except Exception as e: logger.error(f"Error listing admins: {e}")

def toggle_free_mode_callback(call):
    global FREE_MODE
    FREE_MODE = not FREE_MODE
    logger.info(f"Free mode set to {FREE_MODE} by {call.from_user.id}")
    bot.answer_callback_query(call.id, f"Free mode {'ON' if FREE_MODE else 'OFF'}")
    try:
        bot.edit_message_text(
            f"💰 Free mode is now {'ON' if FREE_MODE else 'OFF'}.\n"
            f"Free users get {FREE_MODE_LIMIT} file(s) each.",
            call.message.chat.id, call.message.message_id,
            reply_markup=create_admin_panel(), parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error toggling free mode: {e}")


def check_join_callback(call):
    uid = call.from_user.id
    JOIN_CACHE.pop(uid, None)
    if uid == OWNER_ID or uid in admin_ids or is_channel_member(uid):
        bot.answer_callback_query(call.id, "✅ Verified.")
        try:
            bot.edit_message_text("✅ Verified. Send /start to continue.",
                                  call.message.chat.id, call.message.message_id)
        except Exception:
            pass
    else:
        bot.answer_callback_query(call.id, "❌ Not joined yet.", show_alert=True)


def all_files_callback(call):
    """Admin: har user ki har file, tap par manage panel (start/stop/restart/logs/delete)."""
    bot.answer_callback_query(call.id)
    try:
        markup = types.InlineKeyboardMarkup(row_width=1)
        total = 0
        shown = 0
        owners = [uid for uid, files in user_files.items() if files]
        for owner_id in sorted(owners):
            for file_name, file_type in sorted(user_files[owner_id]):
                total += 1
                if shown >= 50:
                    continue
                icon = "🟢" if is_bot_running(owner_id, file_name) else "🔴"
                label = f"{icon} {file_name} · {owner_id}"
                markup.add(types.InlineKeyboardButton(label, callback_data=f'file_{owner_id}_{file_name}'))
                shown += 1
        markup.add(types.InlineKeyboardButton('🔙 Back to Admin', callback_data='admin_panel'))

        if total == 0:
            header = "📂 *All Files*\n\nNo files uploaded yet."
        else:
            header = (f"📂 *All Files* — {total} file(s) from {len(owners)} user(s)\n"
                      "Tap a file to manage it.")
            if total > shown:
                header += f"\nShowing first {shown}."
        bot.edit_message_text(header, call.message.chat.id, call.message.message_id,
                              reply_markup=markup, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error listing all files: {e}", exc_info=True)


def all_users_callback(call):
    bot.answer_callback_query(call.id)
    try:
        users = sorted(active_users)
        lines = [f"👥 *All Users* — {len(users)} total", ""]
        for uid in users[:60]:
            files = user_files.get(uid, [])
            sub = user_subscriptions.get(uid)
            tag = " ⭐" if sub else ""
            lines.append(f"`{uid}` — {len(files)} file(s){tag}")
        if len(users) > 60:
            lines.append(f"... and {len(users) - 60} more")
        if not users:
            lines.append("No users yet.")
        text = "\n".join(lines)
        bot.edit_message_text(text[:3900], call.message.chat.id, call.message.message_id,
                              reply_markup=create_admin_panel(), parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error listing users: {e}", exc_info=True)


def add_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "💳 Enter User ID & days (e.g., `12345678 30`).\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_add_subscription_details)

def process_add_subscription_details(message):
    admin_id_check = message.from_user.id 
    if admin_id_check not in admin_ids: bot.reply_to(message, "⚠️ Not authorized."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Sub add cancelled."); return
    try:
        parts = message.text.split();
        if len(parts) != 2: raise ValueError("Incorrect format")
        sub_user_id = int(parts[0].strip()); days = int(parts[1].strip())
        if sub_user_id <= 0 or days <= 0: raise ValueError("User ID/days must be positive")

        current_expiry = user_subscriptions.get(sub_user_id, {}).get('expiry')
        start_date_new_sub = datetime.now() # Renamed
        if current_expiry and current_expiry > start_date_new_sub: start_date_new_sub = current_expiry
        new_expiry = start_date_new_sub + timedelta(days=days)
        save_subscription(sub_user_id, new_expiry)

        logger.info(f"Sub for {sub_user_id} by admin {admin_id_check}. Expiry: {new_expiry:%Y-%m-%d}")
        bot.reply_to(message, f"✅ Sub for `{sub_user_id}` by {days} days.\nNew expiry: {new_expiry:%Y-%m-%d}")
        try: bot.send_message(sub_user_id, f"🎉 Sub activated/extended by {days} days! Expires: {new_expiry:%Y-%m-%d}.")
        except Exception as e: logger.error(f"Failed to notify {sub_user_id} of new sub: {e}")
    except ValueError as e:
        bot.reply_to(message, f"⚠️ Invalid: {e}. Format: `ID days` or /cancel.")
        msg = bot.send_message(message.chat.id, "💳 Enter User ID & days, or /cancel.")
        bot.register_next_step_handler(msg, process_add_subscription_details)
    except Exception as e: logger.error(f"Error processing add sub: {e}", exc_info=True); bot.reply_to(message, "Error.")

def remove_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "💳 Enter User ID to remove sub.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_remove_subscription_id)

def process_remove_subscription_id(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids: bot.reply_to(message, "⚠️ Not authorized."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Sub removal cancelled."); return
    try:
        sub_user_id_remove = int(message.text.strip()) # Renamed
        if sub_user_id_remove <= 0: raise ValueError("ID must be positive")
        if sub_user_id_remove not in user_subscriptions:
            bot.reply_to(message, f"⚠️ User `{sub_user_id_remove}` no active sub in memory."); return
        remove_subscription_db(sub_user_id_remove) 
        logger.warning(f"Sub removed for {sub_user_id_remove} by admin {admin_id_check}.")
        bot.reply_to(message, f"✅ Sub for `{sub_user_id_remove}` removed.")
        try: bot.send_message(sub_user_id_remove, "ℹ️ Your subscription removed by admin.")
        except Exception as e: logger.error(f"Failed to notify {sub_user_id_remove} of sub removal: {e}")
    except ValueError:
        bot.reply_to(message, "⚠️ Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "💳 Enter User ID to remove sub from, or /cancel.")
        bot.register_next_step_handler(msg, process_remove_subscription_id)
    except Exception as e: logger.error(f"Error processing remove sub: {e}", exc_info=True); bot.reply_to(message, "Error.")

def check_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "💳 Enter User ID to check sub.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_check_subscription_id)

def process_check_subscription_id(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids: bot.reply_to(message, "⚠️ Not authorized."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Sub check cancelled."); return
    try:
        sub_user_id_check = int(message.text.strip()) # Renamed
        if sub_user_id_check <= 0: raise ValueError("ID must be positive")
        if sub_user_id_check in user_subscriptions:
            expiry_dt = user_subscriptions[sub_user_id_check].get('expiry')
            if expiry_dt:
                if expiry_dt > datetime.now():
                    days_left = (expiry_dt - datetime.now()).days
                    bot.reply_to(message, f"✅ User `{sub_user_id_check}` active sub.\nExpires: {expiry_dt:%Y-%m-%d %H:%M:%S} ({days_left} days left).")
                else:
                    bot.reply_to(message, f"⚠️ User `{sub_user_id_check}` expired sub (On: {expiry_dt:%Y-%m-%d %H:%M:%S}).")
                    remove_subscription_db(sub_user_id_check) # Clean up
            else: bot.reply_to(message, f"⚠️ User `{sub_user_id_check}` in sub list, but expiry missing. Re-add if needed.")
        else: bot.reply_to(message, f"ℹ️ User `{sub_user_id_check}` no active sub record.")
    except ValueError:
        bot.reply_to(message, "⚠️ Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "💳 Enter User ID to check, or /cancel.")
        bot.register_next_step_handler(msg, process_check_subscription_id)
    except Exception as e: logger.error(f"Error processing check sub: {e}", exc_info=True); bot.reply_to(message, "Error.")

# --- End Callback Query Handlers ---

# --- Cleanup Function ---
def cleanup():
    logger.warning("Shutdown. Cleaning up processes...")
    script_keys_to_stop = list(bot_scripts.keys()) 
    if not script_keys_to_stop: logger.info("No scripts running. Exiting."); return
    logger.info(f"Stopping {len(script_keys_to_stop)} scripts...")
    for key in script_keys_to_stop:
        if key in bot_scripts: logger.info(f"Stopping: {key}"); kill_process_tree(bot_scripts[key])
        else: logger.info(f"Script {key} already removed.")
    logger.warning("Cleanup finished.")
atexit.register(cleanup)

# --- Main Execution ---
if __name__ == '__main__':
    logger.info("="*40 + "\n🤖 Bot Starting Up...\n" + f"🐍 Python: {sys.version.split()[0]}\n" +
                f"🔧 Base Dir: {BASE_DIR}\n📁 Upload Dir: {UPLOAD_BOTS_DIR}\n" +
                f"📊 Data Dir: {IROTECH_DIR}\n🔑 Owner ID: {OWNER_ID}\n🛡️ Admins: {admin_ids}\n" + "="*40)
    keep_alive()
    logger.info("🚀 Starting polling...")
    while True:
        try:
            bot.infinity_polling(logger_level=logging.INFO, timeout=60, long_polling_timeout=30)
        except requests.exceptions.ReadTimeout: logger.warning("Polling ReadTimeout. Restarting in 5s..."); time.sleep(5)
        except requests.exceptions.ConnectionError as ce: logger.error(f"Polling ConnectionError: {ce}. Retrying in 15s..."); time.sleep(15)
        except Exception as e:
            logger.critical(f"💥 Unrecoverable polling error: {e}", exc_info=True)
            logger.info("Restarting polling in 30s due to critical error..."); time.sleep(30)
        finally: logger.warning("Polling attempt finished. Will restart if in loop."); time.sleep(1)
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
