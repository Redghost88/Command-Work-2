import os
import json
import questionary

# Данные аккаунтов (0-й элемент — никнейм)
account1_info = ["admin"]
account2_info = ["test_user"]

# Списки активных чатов для каждого аккаунта
account1_chats = []
account2_chats = []

# Активный аккаунт: 1 — первый пользователь, 2 — второй пользователь
active_account = 1

# Папка для хранения истории переписок
HISTORY_DIR = "chats_history"


def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')


def get_account_name(account_num):
    """Безопасно возвращает строку-никнейм по номеру аккаунта."""
    if account_num == 1:
        return str(account1_info[0]) if len(account1_info) > 0 else "admin"
    return str(account2_info[0]) if len(account2_info) > 0 else "test_user"


def get_current_user():
    """Возвращает никнейм и список чатов активного пользователя."""
    nickname = get_account_name(active_account)
    chats = account1_chats if active_account == 1 else account2_chats
    return nickname, chats


def get_chat_filepath(user1, user2):
    """Формирует единое имя JSON-файла для диалога двух пользователей."""
    os.makedirs(HISTORY_DIR, exist_ok=True)
    participants = sorted([user1, user2])
    filename = f"{participants[0]}_{participants[1]}.json"
    return os.path.join(HISTORY_DIR, filename)


def load_chat_history(user1, user2):
    """Загружает историю сообщений из JSON-файла."""
    filepath = get_chat_filepath(user1, user2)
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, IOError):
        return []


def save_message(user1, user2, sender, text):
    """Добавляет новое сообщение в JSON-файл переписки."""
    filepath = get_chat_filepath(user1, user2)
    history = load_chat_history(user1, user2)
    history.append({
        "sender": sender,
        "text": text
    })
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=4)


def render_chat_screen(current_user, partner_user):
    """Очищает консоль и отрисовывает шапку чата + всю историю сообщений."""
    clear_console()
    print(f"--- Чат с {partner_user} (введите /exit для выхода) ---\n")

    history = load_chat_history(current_user, partner_user)
    if not history:
        print("Сообщений пока нет. Напишите первым!\n")
    else:
        for msg in history:
            print(f"{msg['sender']}: {msg['text']}")
        print()


def switch_account_menu():
    """Меню выбора доступного аккаунта."""
    global active_account
    acc1_name = get_account_name(1)
    acc2_name = get_account_name(2)

    choice = questionary.select(
        "Выберите аккаунт:",
        choices=[
            questionary.Choice(title=acc1_name, value=1),
            questionary.Choice(title=acc2_name, value=2),
            questionary.Choice(title="Назад", value=0),
        ]
    ).ask()

    clear_console()

    if choice in (1, 2):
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
    current_nickname = get_account_name(active_account)
    current_chats = account1_chats if active_account == 1 else account2_chats

    target_account = 2 if active_account == 1 else 1
    target_nickname = get_account_name(target_account)
    target_chats = account2_chats if active_account == 1 else account1_chats

    entered_name = questionary.text("Введите никнейм пользователя для начала чата:").ask()
    clear_console()

    if not entered_name:
        return

    entered_name = entered_name.strip()

    if entered_name == target_nickname:
        if entered_name not in current_chats:
            current_chats.append(entered_name)
            if current_nickname not in target_chats:
                target_chats.append(current_nickname)
            print(f"Чат с пользователем '{entered_name}' успешно добавлен!\n")
        else:
            print(f"Чат с пользователем '{entered_name}' уже существует.\n")
    else:
        print("Ошибка: неправильный никнейм!\n")


def chat(username):
    """Окно диалога с выбранным пользователем."""
    current_user, _ = get_current_user()
    render_chat_screen(current_user, username)

    while True:
        message = input("> ").strip()

        if message == "/exit":
            clear_console()
            break
        elif not message.startswith("/") and message != "":
            save_message(current_user, username, current_user, message)
            render_chat_screen(current_user, username)


def chats_menu():
    while True:
        _, current_chats = get_current_user()

        choices = [
            questionary.Choice(title=username, value=index)
            for index, username in enumerate(current_chats, start=1)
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
            selected_username = current_chats[choice - 1]
            chat(selected_username)


def main():
    main_menu()


if __name__ == "__main__":
    clear_console()
    main()
