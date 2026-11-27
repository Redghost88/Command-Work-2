import os
import json
import questionary

# Данные аккаунтов (0-й элемент — никнейм)
account1_info = ["admin"]
account2_info = ["test_user"]
account3_info = ["test_user2"]

# Списки активных чатов для каждого аккаунта
# Элемент списка — это отсортированный список участников чата, например: ["admin", "test_user"]
account1_chats = []
account2_chats = []
account3_chats = []

# Активный аккаунт: 1, 2 или 3
active_account = 1

# Папка для хранения истории переписок
HISTORY_DIR = "chats_history"


def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')


def get_account_name(account_num):
    """Безопасно возвращает строку-никнейм по номеру аккаунта."""
    mapping = {
        1: (account1_info, "admin"),
        2: (account2_info, "test_user"),
        3: (account3_info, "test_user2"),
    }
    info_list, default_name = mapping.get(account_num, ([], "unknown"))
    return str(info_list[0]) if len(info_list) > 0 else default_name


def get_chats_by_account(account_num):
    """Возвращает список чатов по номеру аккаунта."""
    if account_num == 1:
        return account1_chats
    elif account_num == 2:
        return account2_chats
    return account3_chats


def get_all_users_map():
    """Возвращает словарь {никнейм: номер_аккаунта} для всех существующих пользователей."""
    return {
        get_account_name(1): 1,
        get_account_name(2): 2,
        get_account_name(3): 3,
    }


def get_current_user():
    """Возвращает никнейм и список чатов активного пользователя."""
    return get_account_name(active_account), get_chats_by_account(active_account)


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


def render_chat_screen(current_user, participants):
    """Очищает консоль и отрисовывает шапку чата + всю историю сообщений."""
    clear_console()
    title = format_chat_title(participants, current_user)
    print(f"--- {title} (введите /exit для выхода) ---\n")

    history = load_chat_history(participants)
    if not history:
        print("Сообщений пока нет. Напишите первым!\n")
    else:
        for msg in history:
            print(f"{msg['sender']}: {msg['text']}")
        print()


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
        print(f"Вы переключились на аккаунт: {current_name}\n")


def settings_menu():
    while True:
        current_nickname, _ = get_current_user()

        choice = questionary.select(
            "Настройки:",
            choices=[
                questionary.Choice(title=f"Сменить аккаунт (сейчас: {current_nickname})", value=1),
                questionary.Choice(title="Назад", value=0),
            ]
        ).ask()

        clear_console()

        if choice == 1:
            switch_account_menu()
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
        "Введите никнейм пользователя (или несколько через запятую для группы):"
    ).ask()
    clear_console()

    if not entered_text:
        return

    # Разбиваем ввод по запятым и убираем лишние пробелы и дубликаты
    entered_names = list(dict.fromkeys(
        name.strip() for name in entered_text.split(",") if name.strip()
    ))

    if not entered_names:
        print("Ошибка: пустой ввод!\n")
        return

    # Проверяем, что все введенные пользователи существуют и среди них нет самого себя
    for name in entered_names:
        if name not in users_map:
            print(f"Ошибка: пользователь '{name}' не найден!\n")
            return
        if name == current_nickname:
            print("Ошибка: нельзя добавить самого себя!\n")
            return

    # Формируем единый отсортированный список участников чата
    participants = sorted([current_nickname] + entered_names)

    if participants in current_chats:
        print("Такой чат уже существует!\n")
        return

    # Добавляем чат каждому из участников (если введено >= 2 собеседников, это групповой чат)
    for member_name in participants:
        member_acc_num = users_map[member_name]
        member_chats = get_chats_by_account(member_acc_num)
        if participants not in member_chats:
            member_chats.append(participants)

    if len(entered_names) >= 2:
        print(f"Групповой чат с {', '.join(entered_names)} успешно создан!\n")
    else:
        print(f"Чат с пользователем '{entered_names[0]}' успешно добавлен!\n")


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
            questionary.Choice(title=format_chat_title(participants, current_user), value=index)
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
