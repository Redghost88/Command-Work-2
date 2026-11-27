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
        "chats": []
    },
    "2": {
        "nickname": "test_user",
        "chats": []
    },
    "3": {
        "nickname": "test_user2",
        "chats": []
    }
}

# Активный аккаунт: "1", "2", "3" и т.д.
active_account = "1"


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


def save_message(participants, sender, text):
    """Добавляет новое сообщение в JSON-файл переписки."""
    filepath = get_chat_filepath(participants)
    history = load_chat_history(participants)
    history.append({
        "sender": sender,
        "text": text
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
    """Очищает консоль и отрисовывает шапку чата + историю."""
    clear_console()
    title = format_chat_title(participants, current_user)
    print(f"--- {title} (/exit для выхода) ---\n")

    history = load_chat_history(participants)
    if not history:
        print("Сообщений пока нет. Напишите первым!\n")
    else:
        for msg in history:
            print(f"{msg['sender']}: {msg['text']}")
        print()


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

    # Генерируем следующий свободный числовой ID (в виде строки)
    existing_ids = [int(k) for k in data.keys() if k.isdigit()]
    next_id = str(max(existing_ids, default=0) + 1)

    data[next_id] = {
        "nickname": new_nickname,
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

    # 1. Обновляем никнейм текущего аккаунта
    data[acc_key]["nickname"] = new_nickname

    # 2. Обновляем никнейм в списках чатов всех аккаунтов и переименовываем файлы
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

    # Сохраняем обновленные данные пользователей в data/user_data.json
    save_user_data(data)

    # 3. Проверяем остальные JSON-файлы в data/chats_history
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

        choice = questionary.select(
            f"Аккаунт: {nickname}",
            choices=[
                questionary.Choice(title="Чаты", value=1),
                questionary.Choice(title="Настройки", value=3),
                questionary.Choice(title="Выход", value=0),
            ]
        ).ask()

        clear_console()

        if choice == 1:
            chats_menu()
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


def chat(participants):
    """Окно личного или группового диалога."""
    current_user, _ = get_current_user()
    render_chat_screen(current_user, participants)

    while True:
        message = input("> ").strip()

        if message == "/exit":
            clear_console()
            break
        elif not message.startswith("/") and message != "":
            save_message(participants, current_user, message)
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
    init_storage()
    main_menu()


if __name__ == "__main__":
    clear_console()
    main()
