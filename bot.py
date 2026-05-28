from flask import Flask, request
import telebot
import json

from telebot.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    InputMediaPhoto,
    InputMediaVideo
)

import threading
import time
import io

import logging
import sys
import traceback

# ================= CONFIG =================

BOT_TOKEN = "8720627936:AAF-VWd3VHSJr3R3RG9Q5OoP4w2ng2G2IHM"
BOT_USERNAME = "Skirk7bot"

OWNER_ID = 8310029561
ADMINS = set()
USERS = set()
NEW_USERS_COUNT = 0
DATA = {}

# ================= STORAGE CHANNELS =================

INDEX_CHANNEL_ID = -1003873964281   # Skirk Index
INDEX_FILENAME = "index.txt"

KEYS_CHANNEL_ID = -1003743227241    # Skirk Post Keys
KEYS_FILENAME = "edit_keys.txt"

USERS_CHANNEL_ID = -1003812763460   # Skirk Users
USERS_FILENAME = "users.txt"

BRAND_IMAGE_FILE_ID = "AgACAgUAAxkBAAMHaanp7N59nlf4x4Rs7RSO8fkV08wAAscNaxvNI1FVbCQm0TMyEG4BAAMCAAN4AAM6BA"

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
app = Flask(__name__)

# ================= POST TARGETS =================
POST_TARGETS = {

    "of": {
        "id": -1003818290394,
        "backup_id": -1003854151104,
        "backup": "https://t.me/+W-xTM49daNc5MmE1"
    },

    "kor": {
        "id": -1003675956320,
        "backup_id": -1003728075838,
        "backup": "https://t.me/+Hq9TE_g0CaU5NTVl"
    },

    "hg": {
        "id": -1003863720361,
        "backup_id": -1003732768629,
        "backup": "https://t.me/+Tk2eZ6zZGxE4OTZl"
    },

    "hv": {
        "id": -1003889034918
    }

}

# ================= PRIVATE INGEST =================

PRIVATE_CHANNEL_IDS = {

    -1003808138393,  # Skirk Migrate
    -1003742775785,  # Skirk Ingest 2
    -1003730663178,  # Skirk Ingest 1

}


# ================= MIGRATION =================

MIGRATE_CHANNEL_ID = -1003808138393 
MIGRATE_DELAY = 0.5
MIGRATE_KEY_DELAY = 1
PROMO_CHANNELS = [
    {"name": "Korean 🔞", "link": "https://t.me/+_U1yu3azFr42NzQ1"},
    {"name": "Henti 🔥", "link": "https://t.me/+BdhykIykJ6I0NTY1"},
    {"name": "🇯🇵Japanese🥵", "link": "https://t.me/+kFGyjRZVC4FjNWE1"},
    {"name": "Hanime Manga 🦋", "link": "https://t.me/hentai_manga0"},
]

MAIN_CHANNEL = {
    "name": "🔥 MAIN CHANNEL🔥",
    "link": "https://t.me/sparkzanime"
}
# ================= ADMIN commands =================
@bot.message_handler(commands=["fileid"])
def get_file_id(m):

    if not is_admin(m.from_user.id):
        return

    if not m.reply_to_message:
        bot.reply_to(m, "Reply to a file")
        return

    r = m.reply_to_message

    if r.photo:
        fid = r.photo[-1].file_id
    elif r.document:
        fid = r.document.file_id
    elif r.video:
        fid = r.video.file_id
    elif r.audio:
        fid = r.audio.file_id
    else:
        bot.reply_to(m, "Unsupported file")
        return

    bot.reply_to(m, f"`{fid}`", parse_mode="Markdown")

@bot.message_handler(commands=["promotext"])
def set_promo_text(m):
    if not is_admin(m.from_user.id):
        return

    text = m.text.split(maxsplit=1)

    if len(text) < 2:
        bot.reply_to(m, "Usage: /promotext your text here")
        return

    PROMO_CONFIG["text"] = text[1]

    bot.reply_to(m, "✅ Promo text updated")

@bot.message_handler(commands=["analytics"])
def analytics(m):

    if not is_admin(m.from_user.id):
        return

    parts = m.text.split()

    if len(parts) != 2:
        bot.reply_to(m, "Usage:\n/analytics 24\n/analytics 48\n/analytics 168")
        return

    try:
        hours = int(parts[1])
    except:
        bot.reply_to(m, "Invalid number")
        return

    data = analyze_downloads(hours)

    if not data:
        bot.reply_to(m, "No downloads recorded")
        return

    text = f"📊 Deep-Link Analytics ({hours}h)\n\n"

    for key, count in data:
        text += f"{key} → {count}\n"

    bot.reply_to(m, text)

@bot.message_handler(commands=["promoadd"])
def promo_add(m):
    if not is_admin(m.from_user.id):
        return

    parts = m.text.split()

    if len(parts) != 3:
        bot.reply_to(m, "Usage: /promoadd Name https://t.me/channel")
        return

    name = parts[1]
    link = parts[2]

    PROMO_CONFIG["channels"][name] = link

    bot.reply_to(m, f"✅ Promo channel added: {name}")

@bot.message_handler(commands=["promoremove"])
def promo_remove(m):
    if not is_admin(m.from_user.id):
        return

    parts = m.text.split()

    if len(parts) != 2:
        bot.reply_to(m, "Usage: /promoremove Name")
        return

    removed = PROMO_CONFIG["channels"].pop(parts[1], None)

    if removed:
        bot.reply_to(m, "✅ Channel removed")
    else:
        bot.reply_to(m, "❌ Channel not found")

@bot.message_handler(commands=["promoimage"])
def promo_image(m):

    if not is_admin(m.from_user.id):
        return

    if not m.reply_to_message or not m.reply_to_message.photo:
        bot.reply_to(m, "❌ Reply to an image with /promoimage")
        return

    fid = m.reply_to_message.photo[-1].file_id

    PROMO_CONFIG["image"] = fid

    bot.reply_to(m, "✅ Promo image saved")

@bot.message_handler(commands=["promolist"])
def promo_list(m):
    if not is_admin(m.from_user.id):
        return

    text = f"Promo text:\n{PROMO_CONFIG['text']}\n\nChannels:\n"

    for name, link in PROMO_CONFIG["channels"].items():
        text += f"{name} -> {link}\n"

    bot.reply_to(m, text)

@bot.message_handler(commands=["captionsave"])
def caption_save_toggle(m):

    if not is_admin(m.from_user.id):
        return

    global CAPTION_SAVE_MODE

    parts = m.text.split()

    if len(parts) != 2:
        bot.reply_to(m, "Usage:\n/captionsave on\n/captionsave off")
        return

    mode = parts[1].lower()

    if mode == "on":
        CAPTION_SAVE_MODE = True
        bot.reply_to(m, "✅ Caption save mode ENABLED")

    elif mode == "off":
        CAPTION_SAVE_MODE = False
        bot.reply_to(m, "🛑 Caption save mode DISABLED")

    else:
        bot.reply_to(m, "❌ Use: on / off")

# ================= CAPTION SAVE MODE =================

CAPTION_SAVE_MODE = False

# ================= STORAGE =================

FILES = {}
UPLOAD_BUFFER = []
SEEN_FILE_IDS = set()
DOWNLOAD_LOG = []

# ================= PROMO CONFIG =================

PROMO_CONFIG = {
    "image": None,
    "text": "📢 More anime drops here 👇",
    "channels": {}
}

# ================= BROADCAST SIMPLE =================

@bot.message_handler(commands=["broadcast"])
def broadcast(m):

    if not is_admin(m.from_user.id):
        return

    if not m.reply_to_message:
        bot.reply_to(m, "❌ Reply to a message to broadcast")
        return

    total = len(USERS)
    sent = 0
    blocked = 0
    failed = 0

    bot.reply_to(m, f"📡 Starting broadcast to {total} users...")

    for uid in USERS:

        try:
            bot.copy_message(
                uid,
                m.chat.id,
                m.reply_to_message.message_id
            )

            sent += 1

        except Exception as e:

            err = str(e).lower()

            if "bot was blocked" in err or "user is deactivated" in err:
                blocked += 1
            else:
                failed += 1

        time.sleep(0.05)  # anti flood protection

    bot.send_message(
        m.chat.id,
        f"""📢 Broadcast finished

👥 Total users: {total}
✅ Sent: {sent}
🚫 Blocked: {blocked}
⚠ Failed: {failed}"""
    )

# ================= POST PRESETS =================

EDIT_PRESETS = {}   # editkey -> {"media": [...], "caption": ...}

POST_DRAFT = {
    "active": False,
    "editkey": None,
    "media": [],     # stores photos/videos
    "caption": None
}

# ================= COOLDOWNS =================

REFRESH_COOLDOWN = {}
SEND_COOLDOWN = {}

REFRESH_COOLDOWN_SECONDS = 6
SEND_COOLDOWN_SECONDS = 10

# ================= TARGET MIGRATION =================

@bot.message_handler(commands=["migrate"])
def migrate_key(m):

    if not is_admin(m.from_user.id):
        return

    parts = m.text.split(maxsplit=1)

    if len(parts) < 2:
        bot.reply_to(m, "Usage: /migrate key")
        return

    key = parts[1].strip().lower()

    if key not in FILES:
        bot.reply_to(m, "❌ Key not found")
        return

    bot.reply_to(m, f"🚚 Migrating `{key}`", parse_mode="Markdown")

    for fid in FILES[key]:

        try:
            bot.send_document(
                MIGRATE_CHANNEL_ID,
                fid,
                caption=key
            )

            time.sleep(MIGRATE_DELAY)

        except:
            pass

    bot.reply_to(m, "✅ Migration finished")

# ================= FULL MIGRATION =================

MIGRATION_RUNNING = False


@bot.message_handler(commands=["migrateall"])
def migrate_all(m):

    global MIGRATION_RUNNING

    if not is_admin(m.from_user.id):
        return

    if MIGRATION_RUNNING:
        bot.reply_to(m, "⚠ Migration already running")
        return

    MIGRATION_RUNNING = True

    bot.reply_to(m, "🚚 Starting full migration...")

    try:

        for key, files in FILES.items():

            # send files first
            for fid in files:

                try:
                    bot.send_document(
                        MIGRATE_CHANNEL_ID,
                        fid
                    )

                    time.sleep(MIGRATE_DELAY)

                except:
                    pass

            # send key AFTER files
            try:
                bot.send_message(
                    MIGRATE_CHANNEL_ID,
                    key
                )

            except:
                pass

            time.sleep(MIGRATE_KEY_DELAY)

        bot.reply_to(m, "✅ Full migration finished")

    finally:
        MIGRATION_RUNNING = False




# ================= AUTH =================

def is_admin(uid):
    return uid == OWNER_ID or uid in ADMINS

# ================= UTIL =================

def auto_delete(chat_id, msg_ids, delay=900):
    def task():
        time.sleep(delay)
        for mid in msg_ids:
            try:
                bot.delete_message(chat_id, mid)
            except:
                pass
    threading.Thread(target=task, daemon=True).start()
def analyze_downloads(hours):

    cutoff = time.time() - (hours * 3600)

    counts = {}

    for ts, key in DOWNLOAD_LOG:

        if ts >= cutoff:
            counts[key] = counts.get(key, 0) + 1

    # sort descending
    sorted_keys = sorted(counts.items(), key=lambda x: x[1], reverse=True)

    return sorted_keys

# ================= INDEX SNAPSHOT =================

def generate_index_text():
    """
    Generate index snapshot from DATA system
    Format:
    # SparkzAnime Index Snapshot
    # keys=5
    # generated=1234567890
    
    [key1]
    file_id_1
    file_id_2
    
    [key2_link]
    https://example.com
    """

    lines = [
        "# SparkzAnime Index Snapshot",
        f"# keys={len(DATA)}",
        f"# generated={int(time.time())}",
        ""
    ]

    for key, entry in DATA.items():
        lines.append(f"[{key}]")

        # Handle both file and link types
        if entry.get("type") == "file":
            lines.extend(entry.get("files", []))
        elif entry.get("type") == "link":
            lines.append(entry.get("url", ""))

        lines.append("")

    return "\n".join(lines)


def upload_index_snapshot():
    """Upload index snapshot to backup channel"""

    try:
        bio = io.BytesIO(generate_index_text().encode("utf-8"))
        bio.name = INDEX_FILENAME
        bot.send_document(INDEX_CHANNEL_ID, bio, caption="📦 index snapshot")
        print(f"✅ Index snapshot uploaded ({len(DATA)} keys)")
    except Exception as e:
        print(f"SNAPSHOT ERROR: {e}")


# ================= INDEX RESTORE =================

@bot.message_handler(commands=["restore"])
def restore_index(m):
    """
    Restore DATA from index snapshot
    
    Usage: Reply to index.txt file with /restore command
    """

    if not is_admin(m.from_user.id) or m.chat.type != "private":
        return

    if not m.reply_to_message or not m.reply_to_message.document:
        bot.reply_to(m, "❌ Reply to an index.txt file with /restore")
        return

    try:
        # Download file
        file_info = bot.get_file(m.reply_to_message.document.file_id)
        raw = bot.download_file(file_info.file_path)
        text = raw.decode("utf-8", errors="ignore")

    except Exception as e:
        bot.reply_to(m, f"❌ Failed to download file: {e}")
        print(f"DOWNLOAD ERROR: {e}")
        return

    # ===== PARSE INDEX FILE =====

    parsed_data = {}
    current_key = None

    for line in text.splitlines():
        line = line.strip()

        # Skip comments and empty lines
        if not line or line.startswith("#"):
            continue

        # Parse key header
        if line.startswith("[") and line.endswith("]"):
            current_key = line[1:-1]
            parsed_data[current_key] = []

        # Parse value (file_id or url)
        elif current_key:
            parsed_data[current_key].append(line)

    if not parsed_data:
        bot.reply_to(m, "❌ No valid data found in file")
        return

    # ===== VALIDATE & RESTORE =====

    restored_keys = []
    failed_keys = []

    for key, values in parsed_data.items():

        # Skip empty entries
        if not values:
            failed_keys.append(f"{key} (no values)")
            continue

        try:
            # Detect type based on value
            first_val = values[0]

            if first_val.startswith("http"):
                # Link type
                DATA[key] = {
                    "type": "link",
                    "url": first_val
                }
                FILES.pop(key, None)  # Remove if exists in old system

            else:
                # File type
                DATA[key] = {
                    "type": "file",
                    "files": values
                }
                FILES[key] = values

            restored_keys.append(key)

        except Exception as e:
            print(f"RESTORE ERROR for key '{key}': {e}")
            failed_keys.append(f"{key} (error: {str(e)[:30]})")

    # ===== FINALIZE RESTORE =====

    try:
        upload_index_snapshot()
    except Exception as e:
        print(f"SNAPSHOT UPLOAD ERROR: {e}")

    # Send summary to user
    summary = (
        "✅ Index restore finished\n\n"
        f"✔️ Restored: {len(restored_keys)}\n"
        f"⚠️ Failed: {len(failed_keys)}"
    )

    bot.reply_to(m, summary)

    # Send detailed report if there are failures
    if failed_keys:
        report = "⚠️ Restore issues detected:\n\n"
        report += "\n".join(f"❌ {k}" for k in failed_keys)

        bot.send_message(OWNER_ID, report)

    # Log restore summary
    print(f"RESTORE: {len(restored_keys)} restored, {len(failed_keys)} failed")

# ============ SAVE USER =============
def save_user(uid):

    global NEW_USERS_COUNT

    if uid in USERS:
        return

    USERS.add(uid)
    NEW_USERS_COUNT += 1

    # only send snapshot every 5 new users
    if NEW_USERS_COUNT < 5:
        return

    try:

        text = "\n".join(str(u) for u in USERS)

        bio = io.BytesIO(text.encode("utf-8"))
        bio.name = USERS_FILENAME

        bot.send_document(
            USERS_CHANNEL_ID,
            bio,
            caption=f"👥 Users snapshot ({len(USERS)})"
        )

        # reset counter after snapshot
        NEW_USERS_COUNT = 0

    except Exception as e:
        print("USER SAVE ERROR:", e)
        traceback.print_exc()

# ================= USERS RESTORE =================

@bot.message_handler(commands=["get"])
def restore_users(m):

    if not is_admin(m.from_user.id):
        return

    # must reply to a users.txt file
    if not m.reply_to_message or not m.reply_to_message.document:
        bot.reply_to(m, "❌ Reply to users.txt file")
        return

    try:
        # download file from Telegram
        file_info = bot.get_file(m.reply_to_message.document.file_id)
        raw = bot.download_file(file_info.file_path)

        text = raw.decode("utf-8", errors="ignore")

        count = 0

        for line in text.splitlines():
            uid = line.strip()

            if uid.isdigit():
                USERS.add(int(uid))
                count += 1

        # rewrite users.txt locally
        with open(USERS_FILENAME, "w") as f:
            for u in USERS:
                f.write(str(u) + "\n")

        bot.reply_to(
            m,
            f"✅ Users restored\n\n👤 Loaded: {count}"
        )

    except Exception as e:
        bot.reply_to(
            m,
            f"❌ Failed to restore users\n\nError: {e}"
        )

# ================= EDIT PRESET BACKUP =================

def save_edit_preset_to_channel(editkey, media, caption):
    """
    Save edit preset with multiple media support
    """

    lines = [f"[edit:{editkey}]"]

    # save media
    for item in media:

        if item["type"] == "photo":
            lines.append(f"photo={item['id']}")

        elif item["type"] == "video":
            lines.append(f"video={item['id']}")

    # save caption
    lines.append(f"caption={caption if caption else 'SKIP'}")
    lines.append("")

    text = "\n".join(lines)

    bio = io.BytesIO(text.encode("utf-8"))
    bio.name = KEYS_FILENAME

    bot.send_document(
        KEYS_CHANNEL_ID,
        bio,
        caption=f"🗝 Edit preset saved: {editkey}"
    )

# ================= EDIT PRESET RESTORE =================

@bot.message_handler(commands=["return"])
def restore_edit_presets(m):

    if not is_admin(m.from_user.id):
        return

    if not m.reply_to_message or not m.reply_to_message.document:
        bot.reply_to(m, "❌ Reply to edit_keys.txt file")
        return

    try:

        file_info = bot.get_file(m.reply_to_message.document.file_id)
        raw = bot.download_file(file_info.file_path)

        text = raw.decode("utf-8", errors="ignore")

        restored = 0
        current = None
        media = []
        caption = None

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            # -------- new preset block --------
            if line.startswith("[edit:") and line.endswith("]"):

                if current:
                    EDIT_PRESETS[current] = {
                        "media": media,
                        "caption": caption if caption != "SKIP" else None
                    }
                    restored += 1

                current = line[6:-1]
                media = []
                caption = None
                continue

            # -------- media parsing --------
            if line.startswith("photo="):

                fid = line.split("=",1)[1]

                media.append({
                    "type": "photo",
                    "id": fid
                })

                continue

            if line.startswith("video="):

                fid = line.split("=",1)[1]

                media.append({
                    "type": "video",
                    "id": fid
                })

                continue

            # -------- caption --------
            if line.startswith("caption="):
                caption = line.split("=",1)[1]

        # -------- finalize last preset --------
        if current:

            EDIT_PRESETS[current] = {
                "media": media,
                "caption": caption if caption != "SKIP" else None
            }

            restored += 1

        bot.reply_to(
            m,
            f"✅ Edit presets restored\n\nLoaded: {restored}"
        )

    except Exception as e:

        bot.reply_to(
            m,
            f"❌ Restore failed\n\n{e}"
        )

# ================= INGEST =================

@bot.channel_post_handler(content_types=["document", "video", "photo", "audio"])
def ingest_file(m):
    """Handle file uploads from private channel"""

    if m.chat.id not in PRIVATE_CHANNEL_IDS:
        return

    # Extract file ID based on content type
    fid = (
        m.document.file_id if m.document else
        m.video.file_id if m.video else
        m.photo[-1].file_id if m.photo else
        m.audio.file_id
    )

    # Avoid duplicate file ingestion
    if fid in SEEN_FILE_IDS:
        return

    SEEN_FILE_IDS.add(fid)

    # ===== CAPTION SAVE MODE (migration) =====

    if CAPTION_SAVE_MODE and m.caption:
        key = m.caption.strip().lower().replace(" ", "_")
        FILES.setdefault(key, []).append(fid)
        upload_index_snapshot()
        bot.send_message(OWNER_ID, f"📦 Migrated `{key}` (1 file)", parse_mode="Markdown")
        return

    # ===== NORMAL MODE =====

    UPLOAD_BUFFER.append(fid)


@bot.channel_post_handler(content_types=["text"])
def bind_key(m):
    """
    Bind key to files or links
    
    Usage:
      - "mykey" → binds UPLOAD_BUFFER to this key
      - "mykey https://example.com" → saves as link
    """

    if m.chat.id not in PRIVATE_CHANNEL_IDS:
        return

    text = m.text.strip()
    parts = text.split(maxsplit=1)

    key = parts[0].lower().replace(" ", "_")
    extra = parts[1].strip() if len(parts) > 1 else None

    # ===== LINK INGEST =====

    if extra and extra.startswith("http"):

        # ✅ Clear buffer to prevent contamination
        UPLOAD_BUFFER.clear()

        # ⚠️ Warn if overwriting existing key
        if key in DATA:
            bot.send_message(OWNER_ID, f"⚠️ Overwriting existing key `{key}`", parse_mode="Markdown")

        DATA[key] = {
            "type": "link",
            "url": extra
        }

        # ✅ Persist links across restarts
        upload_index_snapshot()

        bot.send_message(OWNER_ID, f"🔗 Saved LINK `{key}`\n`{extra}`", parse_mode="Markdown")
        return

    # ===== FILE INGEST =====

    if not UPLOAD_BUFFER:
        bot.send_message(OWNER_ID, f"❌ No files in buffer for key `{key}`", parse_mode="Markdown")
        return

    # ⚠️ Warn if overwriting existing key
    if key in DATA:
        bot.send_message(OWNER_ID, f"⚠️ Overwriting existing key `{key}`", parse_mode="Markdown")

    # Save in both systems (compatibility)
    FILES.setdefault(key, []).extend(UPLOAD_BUFFER)

    DATA[key] = {
        "type": "file",
        "files": list(UPLOAD_BUFFER)
    }

    file_count = len(UPLOAD_BUFFER)
    UPLOAD_BUFFER.clear()

    upload_index_snapshot()

    bot.send_message(
        OWNER_ID,
        f"📦 Saved FILE `{key}`\n✅ {file_count} file(s) stored",
        parse_mode="Markdown"
    )
# ================= DELIVERY =================

def send_files(chat_id, key):
    """
    Clean Delivery Flow:
      1. Cooldown check
      2. Validate key
      3. Brand header
      4. Deliver (file OR link)
      5. Post-delivery message
      6. Promo channels (only for files)
      7. Auto-delete
    """

    now = time.time()
    last = SEND_COOLDOWN.get((chat_id, key), 0)

    if now - last < SEND_COOLDOWN_SECONDS:
        bot.send_message(chat_id, "⏳ Please wait before requesting again")
        return

    sent = []

    # ===== VALIDATE KEY =====

    if key in DATA:
        data = DATA[key]
        dtype = data.get("type")
        files = data.get("files", [])
        delivery_url = data.get("url")

    elif key in FILES:
        files = FILES[key]

        # self-heal
        DATA[key] = {
            "type": "file",
            "files": list(files)
        }

        dtype = "file"
        delivery_url = None

    else:
        bot.send_message(chat_id, "❌ Invalid or expired key")
        return

    SEND_COOLDOWN[(chat_id, key)] = now

    # ===== EARLY VALIDATION =====

    if dtype == "file" and not files:
        bot.send_message(chat_id, "❌ No files found")
        return

    if dtype == "link" and (not delivery_url or not delivery_url.startswith("http")):
        bot.send_message(chat_id, "❌ Invalid link stored")
        print(f"INVALID LINK for key '{key}': {delivery_url}")
        return

    # ===== BRAND HEADER =====

    try:
        msg = bot.send_photo(
            chat_id,
            BRAND_IMAGE_FILE_ID,
            caption="⚡ SPARKZANIME DROP ⚡"
        )
        sent.append(msg.message_id)
    except Exception as e:
        print(f"BRAND ERROR: {e}")

    # ================= FILE DELIVERY ==========================

    if dtype == "file":

        for fid in files:

            try:
                msg = bot.send_document(chat_id, fid)
                sent.append(msg.message_id)

            except Exception:

                try:
                    msg = bot.send_photo(chat_id, fid)
                    sent.append(msg.message_id)

                except Exception:

                    try:
                        msg = bot.send_video(chat_id, fid)
                        sent.append(msg.message_id)

                    except Exception as e:
                        print(f"FILE SEND ERROR [{fid}]: {e}")

        # ===== CLEAN MESSAGE AFTER FILES =====

        msg = bot.send_message(
            chat_id,
            "📥 Your files are above 👆\n\n📢 Check out more content below"
        )
        sent.append(msg.message_id)

        # ===== PROMO CHANNELS =====

        try:
            kb_promo = InlineKeyboardMarkup(row_width=2)

            kb_promo.add(
                InlineKeyboardButton(PROMO_CHANNELS[0]["name"], url=PROMO_CHANNELS[0]["link"]),
                InlineKeyboardButton(PROMO_CHANNELS[1]["name"], url=PROMO_CHANNELS[1]["link"])
            )

            kb_promo.add(
                InlineKeyboardButton(PROMO_CHANNELS[2]["name"], url=PROMO_CHANNELS[2]["link"]),
                InlineKeyboardButton(PROMO_CHANNELS[3]["name"], url=PROMO_CHANNELS[3]["link"])
            )

            kb_promo.add(
                InlineKeyboardButton(MAIN_CHANNEL["name"], url=MAIN_CHANNEL["link"])
            )

            msg = bot.send_message(
                chat_id,
                "📢 Explore more content:",
                reply_markup=kb_promo
            )
            sent.append(msg.message_id)

        except Exception as e:
            print(f"PROMO ERROR: {e}")

    # ================= AUTO DELETE ============================

    if sent:
        auto_delete(chat_id, sent)
    else:
        print(f"WARNING: nothing sent → {chat_id} / {key}")


# ================= START =================

@bot.message_handler(commands=["start"])
def start(m):

    save_user(m.from_user.id)

    parts = m.text.split(maxsplit=1)

    # Case 1: plain /start
    if len(parts) < 2:
        bot.send_message(
            m.chat.id,
            """🎬 Welcome to Sparkzanime Download Hub

Use links shared in our Telegram channels to get anime files.

📢 Channel:
@sparkzanime
"""
        )
        return

    # Case 2: /start <key>
    key = parts[1].strip().lower()

    # ❌ invalid key
    if key not in DATA and key not in FILES:
        bot.send_message(m.chat.id, "❌ Invalid or expired key")
        return

    # ✅ valid key → continue
    DOWNLOAD_LOG.append((time.time(), key))

    # ---------------- TYPE DETECTION ----------------

    if key in DATA:
        data = DATA[key]
        dtype = data.get("type")
    else:
        data = {"type": "file", "files": FILES[key]}
        dtype = "file"

    # ---------------- DELIVERY ----------------

    if dtype == "link":

        link = data.get("url")

        if not link or not link.startswith("http"):
            bot.send_message(m.chat.id, "❌ Invalid link stored")
            return

        kb = InlineKeyboardMarkup(row_width=1)

        kb.add(
            InlineKeyboardButton("🚀 OPEN CONTENT", url=link)
        )

        kb.add(
            InlineKeyboardButton("🎬 Tutorial", url="https://t.me/your_tutorial_link_here")
        )

        sent = []

        # 🔥 BRAND IMAGE FIRST
        try:
            msg = bot.send_photo(
                m.chat.id,
                BRAND_IMAGE_FILE_ID,
                caption="⚡ SPARKZANIME DROP ⚡"
            )
            sent.append(msg.message_id)
        except Exception as e:
            print(f"BRAND ERROR: {e}")

        # 🔥 MAIN MESSAGE
        msg = bot.send_message(
            m.chat.id,
            "Your sauce is ready 🫦\n\nJust a few more steps.\nIf you don't know how to open it, watch the tutorial below 👇",
            reply_markup=kb
        )
        sent.append(msg.message_id)

        # (optional) auto delete
        auto_delete(m.chat.id, sent)

    elif dtype == "file":
        send_files(m.chat.id, key)

    else:
        bot.send_message(m.chat.id, "❌ Unknown content type")


# ================= DOWNLOAD CALLBACK =================

@bot.callback_query_handler(func=lambda call: call.data.startswith("download:"))
def handle_download(call):

    key = call.data.split(":", 1)[1]

    if key not in DATA and key not in FILES:
        bot.answer_callback_query(call.id, "Invalid key")
        return

    files = []

    if key in DATA:
        files = DATA[key].get("files", [])
    elif key in FILES:
        files = FILES[key]

    sent_ids = []

    for fid in files:

        try:
            msg = bot.send_document(call.message.chat.id, fid)

        except Exception:

            try:
                msg = bot.send_photo(call.message.chat.id, fid)

            except Exception:

                try:
                    msg = bot.send_video(call.message.chat.id, fid)

                except Exception as e:
                    print(f"CALLBACK SEND ERROR [{fid}]: {e}")
                    continue

        sent_ids.append(msg.message_id)

    # auto delete after 15 min
    if sent_ids:
        auto_delete(call.message.chat.id, sent_ids)

    bot.answer_callback_query(call.id, "✅ Sent")

# ================= EDIT PRESET FLOW =================

@bot.message_handler(commands=["edit"])
def edit(m):

    if not is_admin(m.from_user.id):
        return

    parts = m.text.split(maxsplit=1)

    if len(parts) < 2:
        bot.reply_to(m, "❌ Usage: /edit <editkey>")
        return

    editkey = parts[1].strip().lower()

    POST_DRAFT["active"] = True
    POST_DRAFT["editkey"] = editkey
    POST_DRAFT["media"] = []
    POST_DRAFT["caption"] = None

    bot.reply_to(
        m,
        f"""🖼 Editing preset `{editkey}`

Send images/videos (max 10)

When finished send caption
or use /skip""",
        parse_mode="Markdown"
    )


# ================= SKIP =================

@bot.message_handler(commands=["skip"])
def skip(m):

    if not POST_DRAFT["active"]:
        return

    if POST_DRAFT["caption"] is None:

        POST_DRAFT["caption"] = "SKIP"
        finalize_edit_preset(m)
        return


# ================= CANCEL =================

@bot.message_handler(commands=["cancel"])
def cancel(m):

    POST_DRAFT["active"] = False
    POST_DRAFT["editkey"] = None
    POST_DRAFT["media"] = []
    POST_DRAFT["caption"] = None

    bot.reply_to(m, "❌ Cancelled")


# ================= ADD IMAGE =================

@bot.message_handler(content_types=["photo"])
def edit_add_photo(m):

    if not POST_DRAFT["active"]:
        return

    if len(POST_DRAFT["media"]) >= 10:
        bot.reply_to(m, "⚠ Max 10 media allowed")
        return

    fid = m.photo[-1].file_id

    POST_DRAFT["media"].append({
        "type": "photo",
        "id": fid
    })

    bot.reply_to(
        m,
        f"📸 Media added ({len(POST_DRAFT['media'])})"
    )


# ================= ADD VIDEO =================

@bot.message_handler(content_types=["video"])
def edit_add_video(m):

    if not POST_DRAFT["active"]:
        return

    if len(POST_DRAFT["media"]) >= 10:
        bot.reply_to(m, "⚠ Max 10 media allowed")
        return

    fid = m.video.file_id

    POST_DRAFT["media"].append({
        "type": "video",
        "id": fid
    })

    bot.reply_to(
        m,
        f"🎬 Media added ({len(POST_DRAFT['media'])})"
    )


# ================= CAPTION =================

@bot.message_handler(func=lambda m: POST_DRAFT["active"] and POST_DRAFT["caption"] is None and not m.text.startswith("/"))
def edit_caption(m):

    POST_DRAFT["caption"] = m.text
    finalize_edit_preset(m)


# ================= SAVE PRESET =================

def save_edit_preset(m):

    editkey = POST_DRAFT["editkey"]

    EDIT_PRESETS[editkey] = {
        "media": POST_DRAFT["media"],
        "caption": POST_DRAFT["caption"]
    }

    POST_DRAFT.update({
        "active": False,
        "editkey": None,
        "media": [],
        "caption": None
    })

    bot.reply_to(
        m,
        f"✅ Saved edit preset `{editkey}`",
        parse_mode="Markdown"
    )

# ================= POST =================

@bot.message_handler(commands=["post"])
def post(m):
    if not is_admin(m.from_user.id):
        return

    try:
        parts = m.text.split()[1:]

        if not parts:
            bot.reply_to(m, "❌ Usage:\n/post channel editkey:key")
            return

        targets = []
        bindings = []

        for p in parts:
            if p in POST_TARGETS:
                targets.append(p)
            else:
                bindings.append(p)

        if not targets:
            bot.reply_to(m, "❌ No valid channels")
            return

        if not bindings:
            bot.reply_to(m, "❌ Missing editkey:key")
            return

        valid_blocks = []

        for raw in bindings:
            if ":" not in raw:
                continue

            editkey, key = raw.split(":", 1)

            editkey = editkey.strip().lower()
            key = key.strip().lower()

            if editkey not in EDIT_PRESETS:
                continue

            if key not in DATA and key not in FILES:
                continue

            valid_blocks.append({
                "editkey": editkey,
                "key": key
            })

        if not valid_blocks:
            bot.reply_to(m, "❌ No valid editkey:key")
            return

        total_posts = 0

        # TARGET LOOP
        for t in targets:
            if t not in POST_TARGETS:
                continue

            main_channel = POST_TARGETS[t]["id"]
            backup_link = POST_TARGETS[t].get("backup")
            backup_channel = POST_TARGETS[t].get("backup_id")

            for block in valid_blocks:
                try:
                    preset = EDIT_PRESETS[block["editkey"]]

                    caption = (
                        preset.get("caption")
                        if preset.get("caption") not in (None, "SKIP")
                        else "🔥 New Drop 🔥"
                    )

                    media_list = preset.get("media", [])[:10]

                    # ========== Properly handle DATA vs FILES ==========
                    if block["key"] in DATA:
                        data = DATA[block["key"]]
                        dtype = data.get("type")
                    elif block["key"] in FILES:
                        data = {"type": "file", "files": FILES[block["key"]]}
                        dtype = "file"
                    else:
                        continue

                    # ========== Build Keyboard ==========
                    kb_main = InlineKeyboardMarkup(row_width=2)

                    download_url = f"https://t.me/{BOT_USERNAME}?start={block['key']}"

                    # TOP ROW (secondary)
                    if backup_link:
                        kb_main.add(
                            InlineKeyboardButton("🎬 Tutorial", url="https://t.me/your_tutorial_link_here"),
                            InlineKeyboardButton("♻️ Backup", url=backup_link)
                        )
                    else:
                        kb_main.add(
                            InlineKeyboardButton("🎬 Tutorial", url="https://t.me/your_tutorial_link_here")
                        )

                    # MAIN CTA (big button)
                    kb_main.add(
                        InlineKeyboardButton("📥 DOWNLOAD NOW", url=download_url)
                    )

                    # BACKUP KEYBOARD
                    kb_backup = kb_main

                    # BUILD MEDIA GROUP
                    media_group = []

                    for media in media_list:
                        if media["type"] == "photo":
                            media_group.append(
                                telebot.types.InputMediaPhoto(media["id"])
                            )
                        elif media["type"] == "video":
                            media_group.append(
                                telebot.types.InputMediaVideo(media["id"])
                            )

                    # MAIN POST
                    if media_group:
                        media_group[-1].caption = caption

                        sent = bot.send_media_group(
                            main_channel,
                            media_group
                        )

                        bot.edit_message_reply_markup(
                            main_channel,
                            sent[-1].message_id,
                            reply_markup=kb_main
                        )
                    else:
                        bot.send_message(
                            main_channel,
                            caption,
                            reply_markup=kb_main
                        )

                    total_posts += 1

                    # BACKUP MIRROR
                    if backup_channel:
                        time.sleep(1)

                        mirror_group = []

                        for media in media_list:
                            if media["type"] == "photo":
                                mirror_group.append(
                                    telebot.types.InputMediaPhoto(media["id"])
                                )
                            elif media["type"] == "video":
                                mirror_group.append(
                                    telebot.types.InputMediaVideo(media["id"])
                                )

                        if mirror_group:
                            mirror_group[-1].caption = caption

                            sent = bot.send_media_group(
                                backup_channel,
                                mirror_group
                            )

                            bot.edit_message_reply_markup(
                                backup_channel,
                                sent[-1].message_id,
                                reply_markup=kb_backup
                            )
                        else:
                            bot.send_message(
                                backup_channel,
                                caption,
                                reply_markup=kb_backup
                            )

                except Exception as block_error:
                    try:
                        bot.send_message(
                            OWNER_ID,
                            f"❌ Post block error\nChannel: {t}\nKey: {block['key']}\n\n{block_error}"
                        )
                    except:
                        pass

                    continue

        bot.reply_to(
            m,
            f"✅ Posted\nChannels: {len(targets)}\nPosts: {total_posts}"
        )

    except Exception as e:
        try:
            bot.send_message(
                OWNER_ID,
                f"🚨 POST COMMAND CRASH\n\n{e}"
            )
        except:
            pass

        bot.reply_to(m, "❌ Post failed")


# ================= FINALIZE EDIT PRESET =================

def finalize_edit_preset(m):

    editkey = POST_DRAFT["editkey"]

    EDIT_PRESETS[editkey] = {
        "media": POST_DRAFT["media"],
        "caption": POST_DRAFT["caption"]
    }

    # backup preset to private channel
    save_edit_preset_to_channel(
        editkey,
        POST_DRAFT["media"],
        POST_DRAFT["caption"]
    )

    POST_DRAFT["active"] = False
    POST_DRAFT["editkey"] = None
    POST_DRAFT["media"] = []
    POST_DRAFT["caption"] = None

    bot.reply_to(
        m,
        f"✅ Saved edit preset `{editkey}`",
        parse_mode="Markdown"
    )

# ================= POSTADD =================

@bot.message_handler(commands=["postadd"])
def post_add(m):

    if not is_admin(m.from_user.id):
        return

    parts = m.text.split()

    if len(parts) < 3:
        bot.reply_to(m, "Usage:\n/postadd key -100xxxxxxxxx [backup_id]")
        return

    key = parts[1].lower()

    try:
        cid = int(parts[2])
    except ValueError:
        bot.reply_to(m, "❌ Invalid channel id")
        return

    backup = None

    if len(parts) == 4:
        try:
            backup = int(parts[3])
        except:
            pass

    POST_TARGETS[key] = {"id": cid}

    if backup:
        POST_TARGETS[key]["backup"] = backup

    bot.reply_to(
        m,
        f"✅ Added `{key}`",
        parse_mode="Markdown"
    )


# ================= POSTREMOVE =================

@bot.message_handler(commands=["postremove"])
def post_remove(m):

    if not is_admin(m.from_user.id):
        return

    parts = m.text.split()

    if len(parts) != 2:
        bot.reply_to(m, "Usage: /postremove key")
        return

    removed = POST_TARGETS.pop(parts[1].lower(), None)

    bot.reply_to(
        m,
        f"✅ Removed `{parts[1]}`" if removed else "❌ Key not found",
        parse_mode="Markdown"
    )


# ================= POSTLIST =================

@bot.message_handler(commands=["postlist"])
def post_list(m):

    if not is_admin(m.from_user.id):
        return

    if not POST_TARGETS:
        bot.reply_to(m, "🚫 No post targets configured")
        return

    text = "📢 *Post Targets*\n\n"

    for k, v in POST_TARGETS.items():

        backup = v.get("backup")

        if backup:
            text += f"`{k}` → `{v['id']}` (backup `{backup}`)\n"
        else:
            text += f"`{k}` → `{v['id']}`\n"

    bot.reply_to(m, text, parse_mode="Markdown")

# ================= LOAD USERS =================

def load_users():
    try:
        with open(USERS_FILENAME, "r") as f:
            for line in f:
                uid = line.strip()
                if uid.isdigit():
                    USERS.add(int(uid))
    except FileNotFoundError:
        pass

# ================= LOGGING =================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# ================= WEBHOOK =================

@app.route("/webhook", methods=["POST"])
def webhook():

    try:
        # read telegram update
        json_str = request.get_data().decode("utf-8")

        try:
            data = json.loads(json_str)
        except Exception as e:
            logging.error("JSON PARSE ERROR: %s", e)
            traceback.print_exc()
            return "Bad update", 200

        # convert to telegram update object
        update = telebot.types.Update.de_json(data)

        # process update
        bot.process_new_updates([update])

    except Exception as e:

        logging.error("WEBHOOK ERROR: %s", e)
        traceback.print_exc()

        try:
            bot.send_message(
                OWNER_ID,
                f"⚠ Webhook error:\n{e}"
            )
        except Exception as notify_error:
            logging.error("OWNER ALERT FAILED: %s", notify_error)

    return "OK", 200


# ================= HEALTH CHECK =================

@app.route("/")
def home():
    return "Bot is alive", 200


# ================= START SERVER =================

try:
    load_users()
    logging.info("Users restored successfully")
except Exception as e:
    logging.error("USER LOAD ERROR: %s", e)
    traceback.print_exc()


if __name__ == "__main__":
    logging.info("🚀 Bot server starting...")
    app.run(host="0.0.0.0", port=8080)
