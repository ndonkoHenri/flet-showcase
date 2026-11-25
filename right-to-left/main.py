import flet as ft

LANGUAGES = {  # code: the language's own name, its direction and the app's words in it
    "en": {
        "name": "English",
        "rtl": False,
        "words": {
            "title": "Settings",
            "edit": "Edit profile",
            "prefs": "Preferences",
            "notifications": "Notifications",
            "dark": "Dark mode",
            "volume": "Volume",
            "account": "Account",
            "name": "Name",
            "privacy": "Privacy",
            "help": "Help",
            "save": "Save",
            "saved": "Saved",
            "direction": "Text direction: left to right",
        },
    },
    "ar": {
        "name": "العربية",
        "rtl": True,
        "words": {
            "title": "الإعدادات",
            "edit": "تعديل الملف الشخصي",
            "prefs": "التفضيلات",
            "notifications": "الإشعارات",
            "dark": "الوضع الداكن",
            "volume": "مستوى الصوت",
            "account": "الحساب",
            "name": "الاسم",
            "privacy": "الخصوصية",
            "help": "المساعدة",
            "save": "حفظ",
            "saved": "تم الحفظ",
            "direction": "اتجاه النص: من اليمين إلى اليسار",
        },
    },
    "he": {
        "name": "עברית",
        "rtl": True,
        "words": {
            "title": "הגדרות",
            "edit": "עריכת פרופיל",
            "prefs": "העדפות",
            "notifications": "התראות",
            "dark": "מצב כהה",
            "volume": "עוצמת קול",
            "account": "חשבון",
            "name": "שם",
            "privacy": "פרטיות",
            "help": "עזרה",
            "save": "שמירה",
            "saved": "נשמר",
            "direction": "כיוון הטקסט: מימין לשמאל",
        },
    },
}


def tile(icon: ft.IconData, title: ft.Text, trailing: ft.Control) -> ft.ListTile:
    """A settings row: an icon in a soft square, a title and a control at the end."""
    return ft.ListTile(
        leading=ft.Container(
            width=40,
            height=40,
            border_radius=12,
            bgcolor=ft.Colors.PRIMARY_CONTAINER,
            content=ft.Icon(icon, color=ft.Colors.PRIMARY, size=22),
        ),
        title=title,
        trailing=trailing,
        content_padding=ft.Padding.symmetric(horizontal=20),
    )


def chevron() -> ft.Icon:
    """The "opens more" arrow at the end of a row (it points the other way in right-to-left)."""
    return ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.ON_SURFACE_VARIANT)


def main(page: ft.Page):
    page.title = "Right to left"
    page.padding = 0
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE)
    texts: list[ft.Text] = []  # every Text that changes with the language; data is its key

    def text(
        key: str,
        size: float | None = None,
        weight: ft.FontWeight | None = None,
        color: ft.ColorValue | None = None,
    ) -> ft.Text:
        """An English Text that follows the language from now on."""
        english = LANGUAGES["en"]["words"][key]
        texts.append(control := ft.Text(english, data=key, size=size, weight=weight, color=color))
        return control

    def section(key: str) -> ft.Container:
        """A small gray heading above a group of rows."""
        return ft.Container(
            padding=ft.Padding.only(left=20, right=20, top=16, bottom=4),
            content=text(
                key, size=14, weight=ft.FontWeight.W_700, color=ft.Colors.ON_SURFACE_VARIANT
            ),
        )

    def words() -> dict[str, str]:
        """The words of the language picked now."""
        return LANGUAGES[language_picker.selected[0]]["words"]

    def handle_language_change(e: ft.Event[ft.SegmentedButton]):
        language = LANGUAGES[e.control.selected[0]]
        page.rtl = language["rtl"]  # one flag mirrors the whole page
        for control in texts:
            control.value = language["words"][control.data]
        direction_icon.icon = (
            ft.Icons.FORMAT_TEXTDIRECTION_R_TO_L
            if page.rtl
            else ft.Icons.FORMAT_TEXTDIRECTION_L_TO_R
        )
        page.update()

    def handle_dark_change(e: ft.Event[ft.Switch]):
        page.theme_mode = ft.ThemeMode.DARK if e.control.value else ft.ThemeMode.LIGHT
        page.update()

    def handle_volume_change(e: ft.Event[ft.Slider]):
        volume_value.value = str(int(e.control.value))
        page.update()

    def handle_name_change(e: ft.Event[ft.TextField]):
        profile_name.value = e.control.value
        page.update()

    page.appbar = ft.AppBar(
        leading=ft.IconButton(ft.Icons.ARROW_BACK),  # points the other way in right-to-left
        title=text("title", weight=ft.FontWeight.W_700),
        actions=[ft.IconButton(ft.Icons.SEARCH), ft.Container(width=8)],
    )
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                width=440,  # phone-shaped on wide windows
                content=ft.Column(
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Column(
                            expand=True,
                            spacing=0,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            scroll=ft.ScrollMode.AUTO,
                            controls=[
                                ft.Container(
                                    margin=ft.Margin.only(left=16, right=16, top=8),
                                    padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                                    border_radius=18,
                                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                                    content=ft.Row(
                                        spacing=14,
                                        controls=[
                                            ft.CircleAvatar(
                                                radius=28,
                                                bgcolor=ft.Colors.PRIMARY,
                                                content=ft.Icon(
                                                    ft.Icons.PERSON, color=ft.Colors.ON_PRIMARY
                                                ),
                                            ),
                                            ft.Column(
                                                spacing=2,
                                                expand=True,
                                                controls=[
                                                    profile_name := ft.Text(
                                                        "Layla Hassan",
                                                        size=19,
                                                        weight=ft.FontWeight.W_700,
                                                    ),
                                                    text(
                                                        "edit",
                                                        size=15,
                                                        color=ft.Colors.ON_SURFACE_VARIANT,
                                                    ),
                                                ],
                                            ),
                                            chevron(),
                                        ],
                                    ),
                                ),
                                section("prefs"),
                                tile(
                                    ft.Icons.NOTIFICATIONS_OUTLINED,
                                    text("notifications"),
                                    ft.Switch(value=True),
                                ),
                                tile(
                                    ft.Icons.DARK_MODE_OUTLINED,
                                    text("dark"),
                                    ft.Switch(value=False, on_change=handle_dark_change),
                                ),
                                tile(
                                    ft.Icons.VOLUME_UP_OUTLINED,
                                    text("volume"),
                                    volume_value := ft.Text("70", size=16),
                                ),
                                ft.Slider(
                                    value=70,
                                    max=100,
                                    divisions=20,
                                    padding=ft.Padding.symmetric(horizontal=28),
                                    on_change=handle_volume_change,
                                ),
                                section("account"),
                                ft.Container(
                                    padding=ft.Padding.only(left=20, right=20, top=8, bottom=4),
                                    content=ft.TextField(
                                        label=text("name"),
                                        value="Layla Hassan",
                                        prefix_icon=ft.Icons.PERSON_OUTLINE,
                                        border_radius=14,
                                        text_size=16,
                                        on_change=handle_name_change,
                                    ),
                                ),
                                tile(ft.Icons.LOCK_OUTLINE, text("privacy"), chevron()),
                                tile(ft.Icons.HELP_OUTLINE, text("help"), chevron()),
                                ft.Container(
                                    padding=ft.Padding.only(left=20, right=20, top=10, bottom=10),
                                    content=ft.FilledButton(
                                        content=text("save", size=16, weight=ft.FontWeight.W_600),
                                        height=52,
                                        style=ft.ButtonStyle(
                                            shape=ft.RoundedRectangleBorder(radius=14)
                                        ),
                                        on_click=lambda: page.show_dialog(
                                            ft.SnackBar(content=ft.Text(words()["saved"]))
                                        ),
                                    ),
                                ),
                            ],
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                direction_icon := ft.Icon(
                                    ft.Icons.FORMAT_TEXTDIRECTION_L_TO_R,
                                    color=ft.Colors.PRIMARY,
                                    size=22,
                                ),
                                text("direction", size=15, color=ft.Colors.ON_SURFACE_VARIANT),
                            ],
                        ),
                        ft.Container(
                            padding=ft.Padding.only(left=20, right=20, top=10, bottom=12),
                            content=(
                                language_picker := ft.SegmentedButton(
                                    selected=["en"],
                                    show_selected_icon=False,
                                    on_change=handle_language_change,
                                    segments=[
                                        ft.Segment(value=code, label=language["name"])
                                        for code, language in LANGUAGES.items()
                                    ],
                                )
                            ),
                        ),
                    ],
                ),
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
