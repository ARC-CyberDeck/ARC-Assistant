import uuid
import flet as ft
from mobile_ui import ask_vektor_stream, extract_file

def main(page: ft.Page):
    page.title = "ARC Assistant"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0d0d0f"
    page.padding = 0

    chats = {str(uuid.uuid4()): []}
    pinned = set()
    cur_id = list(chats.keys())[0]
    state = {"unlim": False, "think": False, "search": False, "file_ctx": ""}

    chat_view = ft.ListView(expand=True, spacing=12, padding=ft.Padding.symmetric(horizontal=24, vertical=16), auto_scroll=True)
    chat_list_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)

    def render_messages():
        chat_view.controls.clear()
        for m in chats[cur_id]:
            is_u = m["role"] == "user"
            bubble = ft.Container(
                content=ft.Text(m["content"], color="#ffffff", size=14.5) if is_u else ft.Markdown(m["content"], selectable=True),
                bgcolor="#1e1f24" if is_u else "transparent",
                border=ft.Border.all(1, "#32343d") if is_u else None,
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=14, vertical=8) if is_u else 4,
                margin=ft.Margin.only(left=80) if is_u else ft.Margin.only(right=40),
                alignment=ft.Alignment(1, 0) if is_u else ft.Alignment(-1, 0),
            )
            chat_view.controls.append(bubble)
        page.update()

    def render_sidebar():
        chat_list_col.controls.clear()
        for cid in sorted(chats.keys(), key=lambda k: k not in pinned):
            raw = chats[cid][0]["content"].replace("\n", " ")[:20] if chats[cid] else "Новый чат"
            title = f"📌 {raw}" if cid in pinned else raw
            sel = cid == cur_id
            chat_list_col.controls.append(
                ft.Container(
                    content=ft.Text(title, color="#ffffff" if sel else "#a1a1aa", size=13),
                    bgcolor="#23252b" if sel else "transparent",
                    border=ft.Border.all(1, "#32343c") if sel else None,
                    border_radius=4,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                    on_click=lambda e, c=cid: switch_chat(c),
                )
            )
        page.update()

    def switch_chat(cid):
        nonlocal cur_id
        cur_id = cid
        render_sidebar()
        render_messages()

    def new_chat(e):
        nonlocal cur_id
        nid = str(uuid.uuid4())
        chats[nid] = []
        cur_id = nid
        render_sidebar()
        render_messages()

    def toggle_pin(e):
        pinned.remove(cur_id) if cur_id in pinned else pinned.add(cur_id)
        render_sidebar()

    def del_chat(e):
        nonlocal cur_id
        chats.pop(cur_id, None)
        pinned.discard(cur_id)
        if not chats:
            chats[str(uuid.uuid4())] = []
        cur_id = list(chats.keys())[-1]
        render_sidebar()
        render_messages()

    settings_box = ft.Container(
        visible=False,
        bgcolor="#191a1f",
        border=ft.Border.all(1, "#2e313a"),
        border_radius=4,
        padding=10,
        content=ft.Column([
            ft.Text("НАСТРОЙКИ", size=11, color="#71717a", weight=ft.FontWeight.BOLD),
            ft.Row([
                ft.Checkbox(label="🔥 Безлимитный режим", value=False, on_change=lambda e: state.update({"unlim": e.control.value})),
                ft.Container(
                    content=ft.Text("?", size=11, color="#a1a1aa", weight=ft.FontWeight.BOLD),
                    width=18, height=18, bgcolor="#272930", border=ft.Border.all(1, "#3f424d"), border_radius=9,
                    alignment=ft.Alignment(0, 0),
                    tooltip="Отключает сухую вежливость. Vektor-3B переходит на дерзкое общение с юмором.",
                ),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ], spacing=6),
    )

    sidebar = ft.Container(
        width=260,
        bgcolor="#141518",
        border=ft.Border.only(right=ft.BorderSide(1, "#26272b")),
        padding=14,
        content=ft.Column([
            ft.Container(
                padding=ft.Padding.only(bottom=10),
                border=ft.Border.only(bottom=ft.BorderSide(1, "#26272b")),
                content=ft.Row([
                    ft.Column([
                        ft.Text("✦ ARC ASSISTANT", size=15, weight=ft.FontWeight.BOLD, color="#ffffff"),
                        ft.Text("Модель: Vektor-3B", size=11, color="#71717a"),
                    ], spacing=2),
                    ft.IconButton(ft.Icons.SETTINGS_OUTLINED, bgcolor="#1f2024", icon_color="#a1a1aa", icon_size=18, width=34, height=34, on_click=lambda e: (setattr(settings_box, "visible", not settings_box.visible), page.update())),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ),
            settings_box,
            ft.Row([
                ft.Button("+ Новый чат", bgcolor="#1f2024", color="#ffffff", height=34, expand=True, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4)), on_click=new_chat),
                ft.IconButton(ft.Icons.PUSH_PIN_OUTLINED, bgcolor="#1f2024", icon_color="#a1a1aa", icon_size=16, width=34, height=34, on_click=toggle_pin),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, bgcolor="#1f2024", icon_color="#a1a1aa", icon_size=16, width=34, height=34, on_click=del_chat),
            ], spacing=6),
            chat_list_col,
        ], spacing=10, expand=True),
    )

    async def pick_file_click(e):
        files = await ft.FilePicker().pick_files()
        if files:
            f = files[0]
            state["file_ctx"] = f"📎 Файл: {f.name}\n{extract_file(f.path)}\n\n"
            file_btn.bgcolor = "#253359"
            file_btn.color = "#93c5fd"
            page.update()

    input_box = ft.TextField(
        hint_text="Спросить Vektor-3B...", border_color="transparent", bgcolor="transparent",
        color="#ffffff", text_size=14.5, multiline=True, min_lines=1, max_lines=3,
    )

    def send_click(e):
        txt = (state["file_ctx"] + input_box.value).strip()
        if not txt:
            return
        input_box.value = ""
        state["file_ctx"] = ""
        file_btn.bgcolor = "#1f2127"
        file_btn.color = "#d4d4d8"
        chats[cur_id].append({"role": "user", "content": txt})
        render_messages()
        render_sidebar()

        bot_md = ft.Markdown("✦ *Vektor-3B думает...*", selectable=True)
        chat_view.controls.append(ft.Container(content=bot_md, padding=4, alignment=ft.Alignment(-1, 0)))
        page.update()

        try:
            full = ""
            for tok in ask_vektor_stream(chats[cur_id], state["unlim"], state["think"], state["search"]):
                full += tok
                bot_md.value = full
                page.update()
            chats[cur_id].append({"role": "assistant", "content": full})
        except Exception as ex:
            bot_md.value = f"⚠️ Ошибка подключения: {ex}"
            page.update()

    def pill(label, key):
        b = ft.Button(label, bgcolor="#1f2127", color="#a1a1aa", height=32, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6), padding=ft.Padding.symmetric(horizontal=12)))
        def click(e):
            state[key] = not state[key]
            b.bgcolor = "#253359" if state[key] else "#1f2127"
            b.color = "#93c5fd" if state[key] else "#a1a1aa"
            page.update()
        b.on_click = click
        return b

    file_btn = ft.Button("Файл", bgcolor="#1f2127", color="#d4d4d8", height=32, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6), padding=ft.Padding.symmetric(horizontal=12)), on_click=pick_file_click)

    dock = ft.Container(
        width=820,
        bgcolor="#16171b",
        border=ft.Border.all(1, "#2f3138"),
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
        margin=ft.Margin.only(bottom=20, left=20, right=20),
        content=ft.Column([
            input_box,
            ft.Row([
                ft.Row([pill("🧠 Размышление", "think"), pill("🌐 Умный поиск", "search"), file_btn], spacing=8),
                ft.IconButton(ft.Icons.ARROW_UPWARD, bgcolor="#4d6bfe", icon_color="#ffffff", width=34, height=34, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6)), on_click=send_click),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ], spacing=6),
    )

    main_area = ft.Container(
        expand=True,
        bgcolor="#0d0d0f",
        content=ft.Column([
            ft.Container(
                padding=ft.Padding.only(left=14, top=14),
                alignment=ft.Alignment(-1, 0),
                content=ft.IconButton(ft.Icons.VIEW_SIDEBAR_OUTLINED, bgcolor="#1a1b20", icon_color="#e4e4e7", icon_size=18, width=32, height=32, on_click=lambda e: (setattr(sidebar, "visible", not sidebar.visible), page.update())),
            ),
            ft.Container(content=chat_view, width=820, expand=True, alignment=ft.Alignment(0, 0)),
            dock,
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True),
    )

    render_sidebar()
    page.add(ft.Row([sidebar, main_area], spacing=0, expand=True))

ft.run(main)
