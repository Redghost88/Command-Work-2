import os
import json
import questionary

# Данные аккаунтов (0-й элемент — никнейм)
account1_info = ["admin"]
account2_info = ["test_user"]
account3_info = ["test_user2"]

# Списки активных чатов для каждого аккаунта
account1_chats = []
account2_chats = []
account3_chats = []

# Активный аккаунт: 1, 2 или 3
active_account = 1

# Папка для хранения истории переписок
HISTORY_DIR = "data/chats_history"


def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')


def get_account_info_list(account_num):
    """Возвращает список данных (accountX_info) по номеру аккаунта."""
    if account_num == 1:
        return account1_info
    elif account_num == 2:
        return account2_info
    return account3_info


def get_account_name(account_num):
    """Безопасно возвращает строку-никнейм по номеру аккаунта."""
    defaults = {1: "admin", 2: "test_user", 3: "test_user2"}
    info_list = get_account_info_list(account_num)
    if len(info_list) > 0:
        return str(info_list[0])
    return defaults.get(account_num, "unknown")


def get_chats_by_account(account_num):
    """Возвращает список чатов по номеру аккаунта."""
    if account_num == 1:
        return account1_chats
    elif account_num == 2:
        return account2_chats
    return account3_chats


def get_all_users_map():
    """Возвращает словарь {никнейм: номер_аккаунта}."""
    return {
        get_account_name(1): 1,
        get_account_name(2): 2,
        get_account_name(3): 3,
    }


def get_current_user():
    """Возвращает никнейм и список чатов активного пользователя."""
    name = get_account_name(active_account)
    chats = get_chats_by_account(active_account)
    return name, chats


def format_chat_title(participants, current_user):
    """Формирует название чата для отображения в меню."""
    others = [user for user in participants if user != current_user]
    if len(participants) > 2:
        return f"Группа: {', '.join(others)}"
    return others[0] if others else current_user


def get_chat_filepath(participants):
    """Формирует единое имя JSON-файла для диалога или группы."""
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


def change_nickname():
    """Смена никнейма активного аккаунта с обновлением чатов и истории."""
    old_nickname, _ = get_current_user()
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

    info_list = get_account_info_list(active_account)
    if info_list:
        info_list[0] = new_nickname
    else:
        info_list.append(new_nickname)

    processed_files = set()

    for acc_num in (1, 2, 3):
        chats_list = get_chats_by_account(acc_num)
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

    if os.path.exists(HISTORY_DIR):
        for fname in os.listdir(HISTORY_DIR):
            if fname.endswith(".json"):
                fpath = os.path.join(HISTORY_DIR, fname)
                if fpath not in processed_files:
                    update_history_sender(fpath, old_nickname, new_nickname)

    print(f"Никнейм успешно изменен на '{new_nickname}'!\n")


def switch_account_menu():
    """Меню выбора доступного аккаунта."""
    global active_account

    choice = questionary.select(
        "Выберите аккаунт:",
        choices=[
            questionary.Choice(title=get_account_name(1), value=1),
            questionary.Choice(title=get_account_name(2), value=2),
            questionary.Choice(title=get_account_name(3), value=3),
            questionary.Choice(title="Назад", value=0),
        ]
    ).ask()

    clear_console()

    if choice in (1, 2, 3):
        active_account = choice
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
                questionary.Choice(title="Сменить никнейм", value=2),
                questionary.Choice(title="Назад", value=0),
            ]
        ).ask()

        clear_console()

        if choice == 1:
            switch_account_menu()
        elif choice == 2:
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
        member_acc_num = users_map[member_name]
        member_chats = get_chats_by_account(member_acc_num)
        if participants not in member_chats:
            member_chats.append(participants)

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
    main_menu()


if __name__ == "__main__":
    clear_console()
    main()
