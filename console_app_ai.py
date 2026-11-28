import os
import json
import questionary

# Пути к директориям и файлам данных
DATA_DIR = "data"
USER_DATA_FILE = os.path.join(DATA_DIR, "user_data.json")
HISTORY_DIR = os.path.join(DATA_DIR, "chats_history")

# Начальные данные по умолчанию (используются при первом запуске)
DEFAULT_USER_DATA = {
    "1": {
        "nickname": "admin",
        "balance": 0,
        "chats": []
    },
    "2": {
        "nickname": "test_user",
        "balance": 0,
        "chats": []
    },
    "3": {
        "nickname": "test_user2",
        "balance": 0,
        "chats": []
    }
}

# Активный аккаунт: "1", "2", "3" и т.д.
active_account = "1"

# ANSI-цвета для выделения сообщений в консоли
COLOR_GIFT = "\033[93m"   # Ярко-желтый / золотой для подарков
COLOR_PIN = "\033[96m"    # Ярко-голубой (Cyan) для закрепленных сообщений
COLOR_RESET = "\033[0m"


def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')


def init_storage():
    """Создает необходимые папки и user_data.json, если их еще нет."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(HISTORY_DIR, exist_ok=True)
    if not os.path.exists(USER_DATA_FILE):
        save_user_data(DEFAULT_USER_DATA)


def load_user_data():
    """Загружает данные всех пользователей из data/user_data.json."""
    init_storage()
    try:
        with open(USER_DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, dict) and data:
                updated = False
                for acc_info in data.values():
                    if "balance" not in acc_info:
                        acc_info["balance"] = 0
                        updated = True
                if updated:
                    save_user_data(data)
                return data
    except (json.JSONDecodeError, IOError):
        pass
    return json.loads(json.dumps(DEFAULT_USER_DATA))


def save_user_data(data):
    """Сохраняет данные всех пользователей в data/user_data.json."""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(USER_DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def get_account_name(account_id):
    """Возвращает никнейм пользователя по его строковому ID."""
    data = load_user_data()
    acc_key = str(account_id)
    if acc_key in data:
        return str(data[acc_key].get("nickname", "unknown"))
    return "unknown"


def get_all_users_map():
    """Возвращает словарь {никнейм: account_id} для всех пользователей."""
    data = load_user_data()
    return {
        str(info.get("nickname")): acc_id
        for acc_id, info in data.items()
        if info.get("nickname")
    }


def get_current_user():
    """Возвращает никнейм и список чатов активного пользователя."""
    data = load_user_data()
    acc_info = data.get(str(active_account), {})
    nickname = str(acc_info.get("nickname", "unknown"))
    chats = acc_info.get("chats", [])
    return nickname, chats


def get_current_balance():
    """Возвращает текущий баланс активного пользователя."""
    data = load_user_data()
    acc_info = data.get(str(active_account), {})
    return acc_info.get("balance", 0)


def format_chat_title(participants, current_user):
    """Формирует название чата для отображения в меню."""
    others = [user for user in participants if user != current_user]
    if len(participants) > 2:
        return f"Группа: {', '.join(others)}"
    return others[0] if others else current_user


def get_chat_filepath(participants):
    """Формирует путь к JSON-файлу диалога в data/chats_history."""
    os.makedirs(HISTORY_DIR, exist_ok=True)
    sorted_users = sorted(participants)
    filename = f"{'_'.join(sorted_users)}.json"
    return os.path.join(HISTORY_DIR, filename)


def load_chat_history(participants):
    """Загружает историю сообщений из JSON-файла."""
    filepath = get_chat_filepath(participants)
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, IOError):
        return []


def save_message(participants, sender, text, msg_type="text", pinned=False):
    """Добавляет новое сообщение в JSON-файл переписки."""
    filepath = get_chat_filepath(participants)
    history = load_chat_history(participants)
    history.append({
        "type": msg_type,
        "sender": sender,
        "text": text,
        "pinned": pinned
    })
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=4)


def update_history_sender(filepath, old_nick, new_nick):
    """Заменяет отправителя в истории и добавляет старый ник в скобках."""
    if not os.path.exists(filepath):
        return
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            history = json.load(file)
    except (json.JSONDecodeError, IOError):
        return

    changed = False
    prefix = f"{old_nick} ("

    for msg in history:
        if msg.get("type") == "gift":
            continue
        sender = msg.get("sender", "")
        if sender == old_nick:
            msg["sender"] = f"{new_nick} ({old_nick})"
            changed = True
        elif sender.startswith(prefix) and sender.endswith(")"):
            initial_nick = sender[len(prefix):-1]
            msg["sender"] = f"{new_nick} ({initial_nick})"
            changed = True

    if changed:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(history, file, ensure_ascii=False, indent=4)


def render_chat_screen(current_user, participants):
    """Очищает консоль и отрисовывает шапку чата, закреп и историю."""
    clear_console()
    title = format_chat_title(participants, current_user)
    balance = get_current_balance()
    is_group = len(participants) > 2

    print(f"--- {title} | Баланс: {balance} ---")
    if is_group:
        print("Команды: /exit, /gift [ник], [сумма], /pin [сообщение]")
    else:
        print("Команды: /exit, /gift [сумма], /pin [сообщение]")

    history = load_chat_history(participants)

    # Отображаем последнее закрепленное сообщение вверху под шапкой
    pinned_msgs = [m for m in history if m.get("pinned")]
    if pinned_msgs:
        latest_pin = pinned_msgs[-1]
        print(
            f"{COLOR_PIN}📌 Закреп: {latest_pin['sender']}: "
            f"{latest_pin['text']}{COLOR_RESET}"
        )
    print()

    if not history:
        print("Сообщений пока нет. Напишите первым!\n")
    else:
        for msg in history:
            if msg.get("type") == "gift":
                print(f"{COLOR_GIFT}{msg['text']}{COLOR_RESET}")
            elif msg.get("pinned"):
                print(
                    f"{COLOR_PIN}📌 {msg['sender']}: "
                    f"{msg['text']}{COLOR_RESET}"
                )
            else:
                print(f"{msg['sender']}: {msg['text']}")
        print()


def shop_menu():
    """Меню магазина для пополнения баланса текущего пользователя."""
    while True:
        nickname, _ = get_current_user()
        balance = get_current_balance()

        choice = questionary.select(
            f"Магазин | Аккаунт: {nickname} | Баланс: {balance}",
            choices=[
                questionary.Choice(title="+100", value=100),
                questionary.Choice(title="+1000", value=1000),
                questionary.Choice(title="+5000", value=5000),
                questionary.Choice(title="+10,000", value=10000),
                questionary.Choice(title="Назад", value=0),
            ]
        ).ask()

        clear_console()

        if choice == 0 or choice is None:
            break
        elif choice in (100, 1000, 5000, 10000):
            data = load_user_data()
            acc_key = str(active_account)
            current_bal = data[acc_key].get("balance", 0)
            data[acc_key]["balance"] = current_bal + choice
            save_user_data(data)
            print(f"На ваш счет зачислено +{choice} ед. валюты!\n")


def add_account():
    """Создает новый аккаунт в data/user_data.json с проверкой уникальности ника."""
    data = load_user_data()
    users_map = get_all_users_map()

    new_nickname = questionary.text(
        "Введите никнейм для нового аккаунта:"
    ).ask()
    clear_console()

    if not new_nickname or not new_nickname.strip():
        print("Создание аккаунта отменено.\n")
        return

    new_nickname = new_nickname.strip()

    if new_nickname in users_map:
        print(f"Ошибка: никнейм '{new_nickname}' уже занят!\n")
        return

    if "," in new_nickname or new_nickname.startswith("/"):
        print("Ошибка: нельзя использовать запятую или '/'.\n")
        return

    existing_ids = [int(k) for k in data.keys() if k.isdigit()]
    next_id = str(max(existing_ids, default=0) + 1)

    data[next_id] = {
        "nickname": new_nickname,
        "balance": 0,
        "chats": []
    }
    save_user_data(data)

    print(f"Аккаунт '{new_nickname}' успешно создан!\n")


def change_nickname():
    """Смена никнейма активного аккаунта в user_data.json и истории."""
    data = load_user_data()
    acc_key = str(active_account)
    old_nickname = str(data[acc_key].get("nickname", "unknown"))
    users_map = get_all_users_map()

    new_nickname = questionary.text(
        f"Новый никнейм (сейчас: {old_nickname}):"
    ).ask()
    clear_console()

    if not new_nickname or not new_nickname.strip():
        print("Смена никнейма отменена.\n")
        return

    new_nickname = new_nickname.strip()

    if new_nickname == old_nickname:
        print("Новый никнейм совпадает с текущим.\n")
        return

    if new_nickname in users_map:
        print(f"Ошибка: никнейм '{new_nickname}' уже занят!\n")
        return

    if "," in new_nickname or new_nickname.startswith("/"):
        print("Ошибка: нельзя использовать запятую или '/'.\n")
        return

    data[acc_key]["nickname"] = new_nickname

    processed_files = set()

    for user_id, user_info in data.items():
        chats_list = user_info.get("chats", [])
        for i, participants in enumerate(chats_list):
            if old_nickname in participants:
                old_path = get_chat_filepath(participants)
                updated = sorted([
                    new_nickname if m == old_nickname else m
                    for m in participants
                ])
                chats_list[i] = updated
                new_path = get_chat_filepath(updated)

                if os.path.exists(old_path) and old_path != new_path:
                    os.replace(old_path, new_path)

                if new_path not in processed_files:
                    update_history_sender(new_path, old_nickname, new_nickname)
                    processed_files.add(new_path)

    save_user_data(data)

    if os.path.exists(HISTORY_DIR):
        for fname in os.listdir(HISTORY_DIR):
            if fname.endswith(".json"):
                fpath = os.path.join(HISTORY_DIR, fname)
                if fpath not in processed_files:
                    update_history_sender(fpath, old_nickname, new_nickname)

    print(f"Никнейм успешно изменен на '{new_nickname}'!\n")


def switch_account_menu():
    """Меню выбора доступного аккаунта из user_data.json."""
    global active_account
    data = load_user_data()

    choices = [
        questionary.Choice(
            title=str(info.get("nickname", acc_id)),
            value=acc_id
        )
        for acc_id, info in data.items()
    ]
    choices.append(questionary.Choice(title="Назад", value=None))

    choice = questionary.select(
        "Выберите аккаунт:",
        choices=choices
    ).ask()

    clear_console()

    if choice is not None and str(choice) in data:
        active_account = str(choice)
        current_name, _ = get_current_user()
        print(f"Вы переключились на: {current_name}\n")


def settings_menu():
    while True:
        current_nick, _ = get_current_user()
        switch_label = f"Сменить аккаунт (сейчас: {current_nick})"

        choice = questionary.select(
            "Настройки:",
            choices=[
                questionary.Choice(title=switch_label, value=1),
                questionary.Choice(title="Создать аккаунт", value=2),
                questionary.Choice(title="Сменить никнейм", value=3),
                questionary.Choice(title="Назад", value=0),
            ]
        ).ask()

        clear_console()

        if choice == 1:
            switch_account_menu()
        elif choice == 2:
            add_account()
        elif choice == 3:
            change_nickname()
        elif choice == 0 or choice is None:
            break


def main_menu():
    while True:
        nickname, _ = get_current_user()
        balance = get_current_balance()

        choice = questionary.select(
            f"Аккаунт: {nickname} | Баланс: {balance}",
            choices=[
                questionary.Choice(title="Чаты", value=1),
                questionary.Choice(title="Магазин", value=2),
                questionary.Choice(title="Настройки", value=3),
                questionary.Choice(title="Выход", value=0),
            ]
        ).ask()

        clear_console()

        if choice == 1:
            chats_menu()
        elif choice == 2:
            shop_menu()
        elif choice == 3:
            settings_menu()
        elif choice == 0 or choice is None:
            print("До свидания!")
            break


def add_chat():
    data = load_user_data()
    current_nickname, current_chats = get_current_user()
    users_map = get_all_users_map()

    entered_text = questionary.text(
        "Введите ник (или несколько через запятую):"
    ).ask()
    clear_console()

    if not entered_text:
        return

    entered_names = list(dict.fromkeys(
        name.strip() for name in entered_text.split(",") if name.strip()
    ))

    if not entered_names:
        print("Ошибка: пустой ввод!\n")
        return

    for name in entered_names:
        if name not in users_map:
            print(f"Ошибка: пользователь '{name}' не найден!\n")
            return
        if name == current_nickname:
            print("Ошибка: нельзя добавить самого себя!\n")
            return

    participants = sorted([current_nickname] + entered_names)

    if participants in current_chats:
        print("Такой чат уже существует!\n")
        return

    for member_name in participants:
        member_id = users_map[member_name]
        member_chats = data[member_id].setdefault("chats", [])
        if participants not in member_chats:
            member_chats.append(participants)

    save_user_data(data)

    if len(entered_names) >= 2:
        names_str = ", ".join(entered_names)
        print(f"Групповой чат с {names_str} создан!\n")
    else:
        print(f"Чат с '{entered_names[0]}' добавлен!\n")


def handle_gift_command(message, current_user, participants):
    """
    Обрабатывает команду /gift:
    - в личном чате: /gift [кол-во валюты] (например: /gift 1000)
    - в групповом чате: /gift [ник], [кол-во] (например: /gift Mayuri Shiina, 1000)
    """
    args = message[len("/gift"):].strip()
    is_group = len(participants) > 2

    if is_group:
        if "," not in args:
            return "Формат для группы: /gift [ник получателя], [кол-во валюты]"
        nick_part, amount_str = args.split(",", 1)
        recipient_nick = nick_part.strip()
        amount_str = amount_str.strip()

        if not recipient_nick or not amount_str:
            return "Формат для группы: /gift [ник получателя], [кол-во валюты]"
    else:
        others = [u for u in participants if u != current_user]
        if not others:
            return "Ошибка: собеседник не найден."
        recipient_nick = others[0]
        amount_str = args

        if not amount_str:
            return "Формат для личного чата: /gift [кол-во валюты]"

    if not amount_str.isdigit() or int(amount_str) <= 0:
        return "Ошибка: сумма подарка должна быть целым положительным числом."

    amount = int(amount_str)

    if recipient_nick == current_user:
        return "Ошибка: нельзя отправить подарок самому себе."

    if recipient_nick not in participants:
        return f"Ошибка: пользователь '{recipient_nick}' не состоит в этом чате."

    data = load_user_data()
    users_map = get_all_users_map()

    if recipient_nick not in users_map:
        return f"Ошибка: пользователь '{recipient_nick}' не найден."

    sender_id = str(active_account)
    recipient_id = users_map[recipient_nick]
    sender_balance = data[sender_id].get("balance", 0)

    if sender_balance < amount:
        return f"Недостаточно валюты! Ваш баланс: {sender_balance}."

    received_amount = int(amount * 0.9)
    data[sender_id]["balance"] = sender_balance - amount
    data[recipient_id]["balance"] = (
        data[recipient_id].get("balance", 0) + received_amount
    )
    save_user_data(data)

    gift_text = (
        f"★ Пользователь {current_user} подарил пользователю "
        f"{recipient_nick} подарок ценой в {amount} ед. валюты! ★"
    )
    save_message(participants, current_user, gift_text, msg_type="gift")
    return None


def handle_pin_command(message, current_user, participants):
    """
    Обрабатывает команду /pin:
    - /pin [текст]: отправляет и сразу закрепляет новое сообщение.
    - /pin (без текста): открывает выбор среди своих сообщений в этом чате для закрепления.
    """
    pin_text = message[len("/pin"):].strip()
    filepath = get_chat_filepath(participants)
    history = load_chat_history(participants)

    if pin_text:
        for msg in history:
            if msg.get("pinned"):
                msg["pinned"] = False
        history.append({
            "type": "text",
            "sender": current_user,
            "text": pin_text,
            "pinned": True
        })
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(history, file, ensure_ascii=False, indent=4)
        return None

    # Собираем все обычные сообщения текущего пользователя в этом чате
    user_messages = [
        (idx, msg) for idx, msg in enumerate(history)
        if msg.get("type") == "text" and (
            msg.get("sender") == current_user
            or msg.get("sender", "").startswith(f"{current_user} (")
        )
    ]

    if not user_messages:
        return "У вас нет сообщений в этом чате. Напишите: /pin [текст сообщения]"

    choices = [
        questionary.Choice(
            title=f"{'📌 ' if msg.get('pinned') else ''}{msg['text']}",
            value=idx
        )
        for idx, msg in reversed(user_messages)
    ]
    choices.append(questionary.Choice(title="Отмена", value=None))

    selected_idx = questionary.select(
        "Выберите свое сообщение для закрепления:",
        choices=choices
    ).ask()

    if selected_idx is None:
        return None

    for idx, msg in enumerate(history):
        msg["pinned"] = (idx == selected_idx)

    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=4)
    return None


def chat(participants):
    """Окно личного или группового диалога."""
    current_user, _ = get_current_user()
    render_chat_screen(current_user, participants)

    while True:
        message = input("> ").strip()

        if message == "/exit":
            clear_console()
            break
        elif message == "/gift" or message.startswith("/gift "):
            error = handle_gift_command(message, current_user, participants)
            render_chat_screen(current_user, participants)
            if error:
                print(f"{error}\n")
        elif message == "/pin" or message.startswith("/pin "):
            error = handle_pin_command(message, current_user, participants)
            render_chat_screen(current_user, participants)
            if error:
                print(f"{error}\n")
        elif not message.startswith("/") and message != "":
            save_message(participants, current_user, message, msg_type="text")
            render_chat_screen(current_user, participants)


def chats_menu():
    while True:
        current_user, current_chats = get_current_user()

        choices = [
            questionary.Choice(
                title=format_chat_title(participants, current_user),
                value=index
            )
            for index, participants in enumerate(current_chats, start=1)
        ]
        choices.append(questionary.Choice(title="+ Добавить чат", value=-1))
        choices.append(questionary.Choice(title="Назад", value=0))

        prompt = "Ваши чаты:" if current_chats else "Список чатов пуст:"

        choice = questionary.select(
            prompt,
            choices=choices
        ).ask()

        clear_console()

        if choice == 0 or choice is None:
            break
        elif choice == -1:
            add_chat()
        else:
            selected_participants = current_chats[choice - 1]
            chat(selected_participants)


def main():
    # Включаем поддержку ANSI-цветов в консоли Windows
    if os.name == 'nt':
        os.system('')
    init_storage()
    main_menu()


if __name__ == "__main__":
    clear_console()
    main()
