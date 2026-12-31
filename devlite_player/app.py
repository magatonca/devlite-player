from __future__ import annotations

import threading
from pathlib import Path

from .database import Database
from .downloader import discover_download_folders
from .library import Library
from .player import GstPlayer
from .queue import PlaybackQueue, QueueItem
from .radios import validate_radio_url
from .settings import DATA_DIR, load_settings, save_settings
from .streaming import SERVICES, open_official_service


def run() -> int:
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk, GLib, Gdk
    except (ImportError, ValueError) as exc:
        print(f"GTK 3/PyGObject indisponível: {exc}")
        return 2
    initialized, _argv = Gtk.init_check()
    if not initialized:
        print("Não foi possível inicializar o GTK: nenhum display gráfico disponível.")
        return 2

    settings = load_settings(); database = Database(DATA_DIR / "library.sqlite3"); queue = PlaybackQueue()
    player = GstPlayer()

    class Window(Gtk.Window):
        def __init__(self) -> None:
            super().__init__(title="DevLite Player 1.0.0"); self.set_default_size(1100, 700); self.set_icon_name("devlite-player")
            self.connect("destroy", self.on_destroy); self.connect("key-press-event", self.on_key)
            self.stack = Gtk.Stack(); self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            self.current_kind: str | None = None; self.current_query = ""
            self.info_lists = {}
            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); body = Gtk.Box(); root.pack_start(body, True, True, 0)
            side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); side.set_margin_start(12); side.set_margin_top(14); side.set_margin_end(10)
            buttons = (("⌂  Início", "home"), ("♫  Músicas", "audio"), ("▣  Vídeos", "video"), ("◉  Álbuns", "albums"), ("♙  Artistas", "artists"), ("☷  Playlists", "playlists"), ("★  Favoritos", "favorites"), ("▱  Pastas", "folders"), ("◉  Streaming e Rádios", "streaming"), ("⚙  Configurações", "settings"))
            for label, name in buttons:
                button = Gtk.Button(label=label); button.set_halign(Gtk.Align.FILL); button.get_style_context().add_class("sidebar-button"); button.connect("clicked", lambda _b, page=name, selected=button: self.activate_nav(page, selected)); side.pack_start(button, False, False, 0)
            body.pack_start(side, False, False, 0)
            self.library_page = self.make_library_page(); self.stack.add_named(self.library_page, "home")
            for name in ("albums", "artists", "playlists", "favorites", "folders", "settings"): self.stack.add_named(self.make_info_page(name), name)
            self.video_page = self.make_video_page(); self.stack.add_named(self.video_page, "video-player")
            body.pack_start(self.stack, True, True, 0); root.pack_start(self.make_controls(), False, False, 0); self.add(root); self.show_page("home")
            player.on_error = lambda message: GLib.idle_add(self.status.set_text, f"Erro: {message}")
            player.on_eos = lambda: GLib.idle_add(self.play_next)
            self.theme_provider = None; self.apply_theme(); self.start_downloader_monitor()

        def make_library_page(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); box.set_margin_top(16); box.set_margin_end(18)
            header = Gtk.Box(spacing=8); self.heading = Gtk.Label(xalign=0); self.heading.get_style_context().add_class("page-title"); header.pack_start(self.heading, True, True, 0); brand = Gtk.Label(label="DEVLITE PLAYER"); brand.get_style_context().add_class("brand"); header.pack_end(brand, False, False, 0); box.pack_start(header, False, False, 0)
            self.search = Gtk.SearchEntry(placeholder_text="Pesquisar por título, artista ou álbum"); self.search.connect("search-changed", lambda entry: self.populate(entry.get_text())); box.pack_start(self.search, False, False, 0)
            self.listbox = Gtk.ListBox(); self.listbox.connect("row-activated", self.activate_row); scroll = Gtk.ScrolledWindow(); scroll.add(self.listbox); box.pack_start(scroll, True, True, 0)
            return box

        def make_video_page(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); self.video = Gtk.DrawingArea(); self.video.set_size_request(640, 360); self.video.set_can_focus(True); self.video.get_style_context().add_class("video-area"); player.set_video_widget(self.video); box.pack_start(self.video, True, True, 0)
            subtitle = Gtk.Button(label="Carregar legenda (.srt, .vtt, .ass)"); subtitle.connect("clicked", self.choose_subtitle); box.pack_start(subtitle, False, False, 4); return box

        def make_info_page(self, name: str):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); box.set_margin_top(18); label = Gtk.Label(xalign=0); label.set_markup(f"<big><b>{name.title()}</b></big>"); box.pack_start(label, False, False, 0)
            if name == "settings":
                theme = Gtk.ComboBoxText(); [theme.append_text(value) for value in ("auto", "claro", "escuro")]; theme.set_active(("auto", "claro", "escuro").index(settings.theme) if settings.theme in ("auto", "claro", "escuro") else 0); theme.connect("changed", lambda widget: self.set_theme(widget.get_active_text())); box.pack_start(Gtk.Label(label="Tema", xalign=0), False, False, 0); box.pack_start(theme, False, False, 0)
            elif name == "folders":
                add = Gtk.Button(label="Adicionar pasta para indexação"); add.connect("clicked", self.choose_folder); box.pack_start(add, False, False, 0); box.pack_start(Gtk.Label(label="O DevLite Downloader é lido somente quando instalado; nenhum arquivo é movido.", xalign=0), False, False, 0)
            else:
                button = Gtk.Button(label="Atualizar"); button.connect("clicked", lambda _b, page=name: self.refresh_info(page)); box.pack_start(button, False, False, 0)
                listing = Gtk.ListBox(); self.info_lists[name] = listing; box.pack_start(listing, True, True, 0)
            return box

        def make_controls(self):
            outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); outer.get_style_context().add_class("bottom-bar"); self.status = Gtk.Label(label="Nenhuma mídia selecionada", xalign=0); outer.pack_start(self.status, False, False, 4); controls = Gtk.Box(spacing=6); controls.set_margin_start(10); controls.set_margin_end(10); controls.set_margin_bottom(8)
            for label, fn in (("⏮", self.play_previous), ("▶", self.toggle_play), ("⏭", self.play_next)):
                button = Gtk.Button(label=label); button.connect("clicked", lambda _b, action=fn: self.run_action(action)); controls.pack_start(button, False, False, 0)
                if label == "▶": self.play_pause_button = button
            self.shuffle_button = Gtk.ToggleButton(label="🔀"); self.shuffle_button.connect("toggled", lambda widget: setattr(queue, "shuffle", widget.get_active())); controls.pack_start(self.shuffle_button, False, False, 0)
            repeat = Gtk.ComboBoxText(); [repeat.append_text(x) for x in ("Sem repetição", "Repetir faixa", "Repetir fila")]; repeat.set_active(0); repeat.connect("changed", lambda widget: setattr(queue, "repeat", ("none", "one", "queue")[widget.get_active()])); controls.pack_start(repeat, False, False, 0)
            self.current_time = Gtk.Label(label="0:00"); controls.pack_start(self.current_time, False, False, 0); self.progress = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1); self.progress.set_draw_value(False); self.progress.connect("value-changed", lambda widget: player.set_position(widget.get_value()) if not getattr(self, "updating_progress", False) else None); controls.pack_start(self.progress, True, True, 0); self.duration_time = Gtk.Label(label="0:00"); controls.pack_start(self.duration_time, False, False, 0)
            volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.01); volume.set_value(settings.volume); volume.set_size_request(90, -1); volume.set_draw_value(False); volume.connect("value-changed", lambda widget: player.set_volume(widget.get_value())); controls.pack_start(volume, False, False, 0)
            speed = Gtk.ComboBoxText(); [speed.append_text(str(x) + "x") for x in (0.75, 1.0, 1.25, 1.5, 2.0)]; speed.set_active(1); speed.connect("changed", lambda widget: player.set_rate(float(widget.get_active_text()[:-1]))); controls.pack_start(speed, False, False, 0)
            equalizer = Gtk.Button(label="EQ"); equalizer.connect("clicked", self.show_equalizer); controls.pack_start(equalizer, False, False, 0); fullscreen = Gtk.Button(label="⛶"); fullscreen.connect("clicked", lambda _b: self.toggle_fullscreen()); controls.pack_start(fullscreen, False, False, 0); outer.pack_start(controls, False, False, 0); GLib.timeout_add(500, self.update_progress); return outer

        def show_page(self, page: str) -> None:
            if page in {"home", "audio", "video", "favorites"}: self.current_kind = "audio" if page == "audio" else "video" if page == "video" else None; self.favorite_filter = page == "favorites"; self.populate(); self.stack.set_visible_child_name("home")
            elif page == "streaming": self.show_streaming()
            elif page in {"albums", "artists", "playlists", "folders", "settings"}: self.stack.set_visible_child_name(page); self.refresh_info(page)

        def activate_nav(self, page: str, selected) -> None:
            for child in selected.get_parent().get_children(): child.get_style_context().remove_class("active")
            selected.get_style_context().add_class("active"); self.show_page(page)

        def refresh_info(self, page: str) -> None:
            listing = self.info_lists.get(page)
            if not listing: return
            for child in listing.get_children(): listing.remove(child)
            rows = database.artists() if page == "artists" else database.albums() if page == "albums" else database.playlists() if page == "playlists" else []
            for row in rows:
                text = f"{row['artist']}  ·  {row['total']} itens" if page == "artists" else f"{row['album']}  —  {row['artist']}  ·  {row['total']} faixas" if page == "albums" else row['name']
                listing.add(Gtk.Label(label=text, xalign=0))
            listing.show_all()

        def populate(self, query: str = "") -> None:
            if hasattr(self, "search"): self.current_query = query
            rows = database.search(self.current_query, self.current_kind) if self.current_query else database.list_media(self.current_kind, getattr(self, "favorite_filter", False))
            self.heading.set_markup(f"<big><b>{'Vídeos' if self.current_kind == 'video' else 'Músicas' if self.current_kind == 'audio' else 'Biblioteca multimídia'}</b></big>")
            for child in self.listbox.get_children(): self.listbox.remove(child)
            for row in rows:
                item = Gtk.ListBoxRow(); item.media = row; item.add(Gtk.Label(label=f"{row['title']}  —  {row['artist'] or 'Artista desconhecido'}  ·  {row['album'] or 'Álbum desconhecido'}", xalign=0)); self.listbox.add(item)
            self.listbox.show_all()

        def activate_row(self, _box, row) -> None:
            rows = database.search(self.current_query, self.current_kind) if self.current_query else database.list_media(self.current_kind)
            queue.replace([QueueItem(item["id"], item["path"], item["title"], item["artist"]) for item in rows], next((i for i, item in enumerate(rows) if item["id"] == row.media["id"]), 0)); self.play_current()

        def play_current(self) -> None:
            item = queue.current
            if item and player.load(item.path):
                database.mark_played(item.media_id or 0); self.status.set_text(f"{item.title} — {item.artist or 'Artista desconhecido'}")
                self.stack.set_visible_child_name("video-player" if Path(item.path).suffix.lower() in {".mp4", ".mkv", ".avi", ".webm", ".mov", ".mpeg", ".mpg"} else "home")

        def choose_subtitle(self, _button) -> None:
            chooser = Gtk.FileChooserDialog(title="Escolher legenda", parent=self, action=Gtk.FileChooserAction.OPEN); chooser.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Abrir", Gtk.ResponseType.OK)
            if chooser.run() == Gtk.ResponseType.OK and queue.current: player.load(queue.current.path, chooser.get_filename())
            chooser.destroy()

        def play_next(self) -> None: queue.next(); self.play_current()
        def run_action(self, action) -> None: action()
        def play_previous(self) -> None: queue.previous(); self.play_current()
        def toggle_play(self) -> None:
            if getattr(self, "playing", False): player.pause(); self.playing = False; self.play_pause_button.set_label("▶")
            else: player.play(); self.playing = True; self.play_pause_button.set_label("⏸")
        def update_progress(self) -> bool:
            if player.pipeline:
                try:
                    position = player.pipeline.query_position(player.Gst.Format.TIME)[1] / player.Gst.SECOND; duration = player.pipeline.query_duration(player.Gst.Format.TIME)[1] / player.Gst.SECOND
                    if duration > 0:
                        self.updating_progress = True; self.progress.set_range(0, duration); self.progress.set_value(position); self.updating_progress = False; self.current_time.set_text(self.format_time(position)); self.duration_time.set_text(self.format_time(duration))
                except (AttributeError, TypeError, ValueError): pass
            return True
        @staticmethod
        def format_time(seconds: float) -> str:
            return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"
        def set_theme(self, theme: str) -> None: settings.theme = theme; save_settings(settings); self.apply_theme()
        def apply_theme(self) -> None:
            screen = Gdk.Screen.get_default()
            if self.theme_provider: Gtk.StyleContext.remove_provider_for_screen(screen, self.theme_provider)
            if settings.theme == "auto": self.theme_provider = None; return
            provider = Gtk.CssProvider(); css = """
            .sidebar-button { border-radius: 8px; padding: 9px; text-align: left; }
            .sidebar-button:hover, .sidebar-button.active { background: #1b7890; color: #ffffff; }
            .page-title { font-size: 20px; font-weight: 700; }
            .brand { color: #31c5b4; font-weight: 700; letter-spacing: 1px; }
            .video-area { background: #000000; }
            .bottom-bar { background: #142331; }
            """;
            if settings.theme == "escuro": css += "window { background: #101820; color: #e9f0f2; } .bottom-bar { background: #0b141d; }"
            provider.load_from_data(css.encode()); Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION); self.theme_provider = provider
        def toggle_fullscreen(self) -> None: self.fullscreen() if not self.is_fullscreen() else self.unfullscreen()
        def on_key(self, _window, event) -> bool:
            key = Gdk.keyval_name(event.keyval)
            if key == "F11": self.toggle_fullscreen(); return True
            if key == "space": player.pause(); return True
            if key == "Escape" and self.is_fullscreen(): self.unfullscreen(); return True
            return False

        def show_equalizer(self, _button) -> None:
            dialog = Gtk.Dialog(title="Equalizador", transient_for=self, flags=Gtk.DialogFlags.MODAL); dialog.add_button("Fechar", Gtk.ResponseType.CLOSE); box = dialog.get_content_area(); combo = Gtk.ComboBoxText(); [combo.append_text(x) for x in ("Flat", "Rock", "Pop", "Clássico", "Jazz")]; combo.set_active(0); combo.connect("changed", lambda widget: player.set_equalizer(widget.get_active_text())); box.pack_start(combo, False, False, 12); dialog.show_all(); dialog.run(); dialog.destroy()

        def show_streaming(self) -> None:
            dialog = Gtk.Dialog(title="Streaming e Rádios Online", transient_for=self, flags=Gtk.DialogFlags.MODAL); dialog.add_button("Fechar", Gtk.ResponseType.CLOSE); area = dialog.get_content_area(); area.set_spacing(8); area.set_margin_start(16); area.set_margin_end(16); area.set_margin_top(16)
            area.pack_start(Gtk.Label(label="Serviços oficiais", xalign=0), False, False, 0)
            for service in SERVICES:
                button = Gtk.Button(label=f"Abrir {service.name}"); button.connect("clicked", lambda _b, item=service: open_official_service(item)); area.pack_start(button, False, False, 0)
            name = Gtk.Entry(placeholder_text="Nome da emissora"); url = Gtk.Entry(placeholder_text="https://exemplo.org/stream"); area.pack_start(Gtk.Label(label="Rádios HTTP(S)", xalign=0), False, False, 6); area.pack_start(name, False, False, 0); area.pack_start(url, False, False, 0)
            radios = Gtk.ListBox(); area.pack_start(radios, True, True, 0)
            def refresh() -> None:
                for child in radios.get_children(): radios.remove(child)
                for row in database.list_radios():
                    item = Gtk.ListBoxRow(); item.radio = row; item.add(Gtk.Label(label=("★ " if row["favorite"] else "☆ ") + f"{row['name']} — {row['url']}", xalign=0)); radios.add(item)
                radios.show_all()
            def add_radio(_button) -> None:
                try: database.save_radio(name.get_text(), validate_radio_url(url.get_text()))
                except ValueError as error: self.status.set_text(str(error))
                else: refresh()
            add = Gtk.Button(label="Adicionar emissora"); add.connect("clicked", add_radio); area.pack_start(add, False, False, 0)
            radios.connect("row-activated", lambda _box, row: player.load(row.radio["url"])); refresh(); dialog.show_all(); dialog.run(); dialog.destroy()

        def choose_folder(self, _button) -> None:
            chooser = Gtk.FileChooserDialog(title="Escolher pasta", parent=self, action=Gtk.FileChooserAction.SELECT_FOLDER); chooser.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Adicionar", Gtk.ResponseType.OK)
            if chooser.run() == Gtk.ResponseType.OK:
                folder = chooser.get_filename()
                def scan_folder() -> None:
                    worker_db = Database(DATA_DIR / "library.sqlite3")
                    try: Library(worker_db).scan([folder])
                    finally: worker_db.close()
                threading.Thread(target=scan_folder, daemon=True).start()
            chooser.destroy()
        def start_downloader_monitor(self) -> None:
            def scan() -> None:
                folders = discover_download_folders()
                if folders:
                    worker_db = Database(DATA_DIR / "library.sqlite3")
                    try: Library(worker_db).scan([str(x) for x in folders])
                    finally: worker_db.close()
                GLib.idle_add(self.populate); GLib.timeout_add_seconds(30, scan_thread)
            def scan_thread() -> bool: threading.Thread(target=scan, daemon=True).start(); return False
            GLib.timeout_add_seconds(1, scan_thread)
        def on_destroy(self, *_args) -> None: settings.volume = 0.8; save_settings(settings); player.close(); database.close(); Gtk.main_quit()

    window = Window(); window.show_all(); Gtk.main(); return 0


if __name__ == "__main__": raise SystemExit(run())
