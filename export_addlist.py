# export_addlist.py
from telethon import TelegramClient, functions, types
import csv
from pathlib import Path
from config import API_ID, API_HASH

# === НАСТРОЙКИ: заполните свои данные ===
SESSION = "export_addlist_session"    # имя сессии (файл создастся рядом)
FOLDER_TITLE = "Конкуренты"    # <-- точное имя папки, созданной по addlist

# ========================================

def peer_to_username(client, peer):
    # Возвращаем (username, title, id, тип)
    if isinstance(peer, types.InputPeerChannel):
        # Нужно получить сам канал по id+access_hash
        # Но в фильтре приходят AbstractInputPeer; проще потом пройти по dialogs
        return None
    return None

async def main():
    # 1) Получаем список диалог-фильтров (папок)
    filters = await client(functions.messages.GetDialogFiltersRequest())
    
    print("🔍 Найденные папки в вашем аккаунте:")
    folder_titles = [
        f.title.text for f in filters.filters 
        if isinstance(f, (types.DialogFilter, types.DialogFilterChatlist))
    ]
    if not folder_titles:
        print("  (не найдено ни одной папки)")
    else:
        for title in folder_titles:
            print(f"  - '{title}'")
    print("-" * 20)

    target_filter = None
    for f in filters.filters:
        if isinstance(f, (types.DialogFilter, types.DialogFilterChatlist)):
            if f.title.text == FOLDER_TITLE:
                target_filter = f
                break

    if not target_filter:
        print(f"❗ Папка с названием '{FOLDER_TITLE}' не найдена. Проверьте имя.")
        return

    # У фильтра есть include_peers/pinned_peers — это «сырой» список пиров.
    # Но удобнее пробежать по диалогам и отфильтровать те, что реально находятся в этой папке.
    # Для этого узнаем ID папки:
    # Увы, API не даёт прямого folder_id по названию фильтра.
    # Поэтому сделаем так:
    #   1) Соберём set() всех peers из include_peers/pinned_peers целевой папки
    #   2) Пройдёмся по dialogs и включим те, чьи peer входит в этот set
    peers_in_filter = set()
    for p in (target_filter.pinned_peers or []):
        peers_in_filter.add((type(p), getattr(p, 'user_id', None), getattr(p, 'chat_id', None), getattr(p, 'channel_id', None)))
    for p in (target_filter.include_peers or []):
        peers_in_filter.add((type(p), getattr(p, 'user_id', None), getattr(p, 'chat_id', None), getattr(p, 'channel_id', None)))

    # Пройдёмся по диалогам и сопоставим
    collected = []
    async for d in client.iter_dialogs():
        entity = d.entity
        # Сопоставляем peer
        if isinstance(entity, types.User):
            key = (types.InputPeerUser, entity.id, None, None)
        elif isinstance(entity, types.Chat):
            key = (types.InputPeerChat, None, entity.id, None)
        elif isinstance(entity, types.Channel):
            key = (types.InputPeerChannel, None, None, entity.id)
        else:
            continue

        if key not in peers_in_filter:
            continue  # диалог не из нашей папки

        # Информация о сущности
        title = getattr(entity, 'title', None) or getattr(entity, 'first_name', '') or ''
        username = getattr(entity, 'username', None)

        # Тип
        is_channel = isinstance(entity, types.Channel) and entity.broadcast
        is_megagroup = isinstance(entity, types.Channel) and entity.megagroup
        is_private = username is None  # нет username → приватная ссылка не генерируется

        link = f"https://t.me/{username}" if username else ""

        collected.append({
            "title": title.strip(),
            "username": username or "",
            "link": link,
            "id": entity.id,
            "is_channel": is_channel,
            "is_megagroup": is_megagroup,
            "is_private": is_private
        })

    # Сортируем по названию
    collected.sort(key=lambda x: (x["username"] == "", x["title"].lower()))

    # Пишем CSV
    out_csv = Path(f"channels_{FOLDER_TITLE}.csv")
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title","username","link","id","is_channel","is_megagroup","is_private"])
        writer.writeheader()
        writer.writerows(collected)

    # Пишем Markdown
    out_md = Path(f"channels_{FOLDER_TITLE}.md")
    with out_md.open("w", encoding="utf-8") as f:
        f.write(f"# Каналы из папки «{FOLDER_TITLE}»\n\n")
        for row in collected:
            if row["link"]:
                f.write(f"- **{row['title']}** — {row['link']}\n")
            else:
                # приватный/без username — оставим без ссылки
                f.write(f"- **{row['title']}** *(без публичного @username)*\n")

    print(f"✅ Готово! Найдено: {len(collected)}")
    print(f"• {out_csv}\n• {out_md}")

if __name__ == "__main__":
    client = TelegramClient(SESSION, API_ID, API_HASH)
    with client:
        client.loop.run_until_complete(main())
