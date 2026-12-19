import flet as ft
from supabase import create_client
from config import SUPABASE_URL, SUPABASE_KEY

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def main(page: ft.Page):
    page.title = "Мои заметки"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F5F6FA"
    page.padding = 20

    current_user = None
    notes = []
    editing_note_id = None

    title_input = ft.TextField(label="Название заметки", border_radius=10)
    body_input = ft.TextField(
        label="Текст заметки",
        multiline=True,
        min_lines=5,
        max_lines=10,
        border_radius=10,
    )
    search_input = ft.TextField(
        hint_text="Поиск заметок...",
        prefix_icon=ft.Icons.SEARCH,
        border_radius=10,
    )
    notes_list = ft.Column(spacing=10)

    def show_message(message):
        page.snack_bar = ft.SnackBar(content=ft.Text(message))
        page.snack_bar.open = True
        page.update()

    def load_notes():
        nonlocal notes
        try:
            result = (
                supabase.table("notes")
                .select("*")
                .order("created_at", desc=True)
                .execute()
            )
            notes = result.data or []
            render_notes()
        except Exception as error:
            show_message(f"Ошибка загрузки: {error}")

    def render_notes():
        notes_list.controls.clear()
        query = (search_input.value or "").strip().lower()
        filtered_notes = [
            note for note in notes
            if query in note["title"].lower() or query in note["body"].lower()
        ]

        if not notes:
            notes_list.controls.append(ft.Text("Пока заметок нет", color="#999999"))
        elif not filtered_notes:
            notes_list.controls.append(ft.Text("Ничего не найдено", color="#999999"))

        for note in filtered_notes:
            note_id = note["id"]
            card = ft.Container(
                content=ft.Column(
                    [
                        ft.Text(note["title"], size=18, weight=ft.FontWeight.BOLD, color="#252A34"),
                        ft.Text(note["body"], color="#555555"),
                        ft.Row(
                            [
                                ft.Button("Редактировать", on_click=lambda e, i=note_id: open_form(i)),
                                ft.Button("Удалить", on_click=lambda e, i=note_id: delete_note(i)),
                            ]
                        ),
                    ],
                    spacing=10,
                ),
                bgcolor="white",
                padding=15,
                border_radius=10,
            )
            notes_list.controls.append(card)
        page.update()

    def delete_note(note_id):
        try:
            supabase.table("notes").delete().eq("id", note_id).execute()
            show_message("Заметка удалена!")
            load_notes()
        except Exception as error:
            show_message(f"Ошибка удаления: {error}")

    def save_note(e):
        nonlocal editing_note_id
        title = (title_input.value or "").strip()
        body = (body_input.value or "").strip()
        if not title or not body:
            show_message("Заполни оба поля!")
            return
        try:
            if editing_note_id is None:
                supabase.table("notes").insert({"title": title, "body": body}).execute()
            else:
                supabase.table("notes").update(
                    {"title": title, "body": body}
                ).eq("id", editing_note_id).execute()
            page.pop_dialog()
            show_message("Заметка сохранена!")
            load_notes()
        except Exception as error:
            show_message(f"Ошибка сохранения: {error}")

    def open_form(note_id=None):
        nonlocal editing_note_id
        editing_note_id = note_id
        if note_id is None:
            title_input.value = ""
            body_input.value = ""
            dialog_title = "Новая заметка"
        else:
            note = next((n for n in notes if n["id"] == note_id), None)
            if note is None:
                return
            title_input.value = note["title"]
            body_input.value = note["body"]
            dialog_title = "Редактировать заметку"

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(dialog_title),
            content=ft.Column([title_input, body_input], tight=True, width=350),
            actions=[
                ft.TextButton("Сохранить", on_click=save_note),
                ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
            ],
        )
        page.show_dialog(dialog)

    def logout(e):
        nonlocal current_user, notes
        try:
            supabase.auth.sign_out()
            current_user = None
            notes = []
            show_login()
        except Exception as error:
            show_message(f"Ошибка выхода: {error}")

    def show_notes_screen():
        page.controls.clear()
        search_input.value = ""
        search_input.on_change = lambda e: render_notes()
        page.add(
            ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Мои заметки", size=30, weight=ft.FontWeight.BOLD, color="#252A34"),
                            ft.Text("Все ваши записи в одном месте", color="#777777"),
                        ],
                        expand=True,
                    ),
                    ft.TextButton("Выйти", on_click=logout),
                ]
            ),
            ft.Divider(),
            search_input,
            ft.Button("＋ Новая заметка", on_click=lambda e: open_form()),
            notes_list,
        )
        load_notes()

    def show_login():
        page.controls.clear()
        email_input = ft.TextField(label="Email", width=350, border_radius=10)
        password_input = ft.TextField(
            label="Пароль", password=True, can_reveal_password=True, width=350, border_radius=10
        )
        confirm_password_input = ft.TextField(
            label="Повторите пароль", password=True, can_reveal_password=True,
            width=350, border_radius=10, visible=False
        )
        register_mode = {"enabled": False}

        subtitle = ft.Text("Войди в свой аккаунт", color="#777777")
        action_button = ft.Button("Войти", width=350)
        switch_button = ft.TextButton("Нет аккаунта? Зарегистрироваться")

        def switch_mode(e):
            register_mode["enabled"] = not register_mode["enabled"]
            confirm_password_input.visible = register_mode["enabled"]
            if register_mode["enabled"]:
                subtitle.value = "Создай новый аккаунт"
                action_button.text = "Зарегистрироваться"
                switch_button.text = "Уже есть аккаунт? Войти"
            else:
                subtitle.value = "Войди в свой аккаунт"
                action_button.text = "Войти"
                switch_button.text = "Нет аккаунта? Зарегистрироваться"
            page.update()

        def authenticate(e):
            nonlocal current_user
            email = (email_input.value or "").strip()
            password = password_input.value or ""
            if not email or not password:
                show_message("Введи email и пароль!")
                return

            try:
                if register_mode["enabled"]:
                    confirm_password = confirm_password_input.value or ""
                    if len(password) < 6:
                        show_message("Пароль должен содержать минимум 6 символов.")
                        return
                    if password != confirm_password:
                        show_message("Пароли не совпадают!")
                        return
                    result = supabase.auth.sign_up({"email": email, "password": password})
                    if result.session:
                        current_user = result.user
                        show_message("Регистрация успешна!")
                        show_notes_screen()
                    else:
                        show_message("Аккаунт создан. Подтверди email, затем войди.")
                        register_mode["enabled"] = False
                        confirm_password_input.visible = False
                        subtitle.value = "Подтверди email и войди в аккаунт"
                        action_button.text = "Войти"
                        switch_button.text = "Нет аккаунта? Зарегистрироваться"
                        page.update()
                else:
                    result = supabase.auth.sign_in_with_password({"email": email, "password": password})
                    current_user = result.user
                    show_notes_screen()
            except Exception as error:
                show_message(f"Ошибка: {error}")

        action_button.on_click = authenticate
        switch_button.on_click = switch_mode

        page.add(
            ft.Column(
                [
                    ft.Text("Мои заметки", size=30, weight=ft.FontWeight.BOLD, color="#252A34"),
                    subtitle,
                    email_input,
                    password_input,
                    confirm_password_input,
                    action_button,
                    switch_button,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=15,
                width=350,
            )
        )
        page.update()

    show_login()


ft.run(main)
