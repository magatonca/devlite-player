from __future__ import annotations

import ctypes
import os
from pathlib import Path
from typing import Callable

from .video_codecs import inspect_video, unavailable_message


class GstPlayer:
    """Adaptador playbin com vídeo embutido via GstVideoOverlay."""

    def __init__(self, on_eos: Callable[[], None] | None = None, on_error: Callable[[str], None] | None = None) -> None:
        self.on_eos, self.on_error = on_eos, on_error
        self.available = False; self.pipeline = None; self.video_widget = None; self.window_handle = 0; self.video_sink_name = None; self.last_codec = None
        self._overlay_set_handle = None
        try:
            import gi
            gi.require_version("Gst", "1.0")
            from gi.repository import Gst
            Gst.init(None); self.Gst = Gst
            self.pipeline = Gst.ElementFactory.make("playbin", "player")
            self.available = self.pipeline is not None
            if self.pipeline:
                self.pipeline.set_property("volume", 0.8)
                self.video_sink_name = self._select_video_sink()
                if self.video_sink_name:
                    sink = Gst.ElementFactory.make(self.video_sink_name, "devlite-video-sink")
                    if sink: self.pipeline.set_property("video-sink", sink)
                bus = self.pipeline.get_bus(); bus.add_signal_watch(); bus.connect("message", self._message); bus.set_sync_handler(self._sync_message, None)
                self._load_overlay_bridge()
        except (ImportError, ValueError):
            pass

    def _select_video_sink(self) -> str | None:
        names = ("glimagesink", "ximagesink", "xvimagesink", "autovideosink") if os.environ.get("WAYLAND_DISPLAY") else ("ximagesink", "glimagesink", "xvimagesink", "autovideosink")
        return next((name for name in names if self.Gst.ElementFactory.find(name)), None)

    def _load_overlay_bridge(self) -> None:
        try:
            library = ctypes.CDLL("libgstvideo-1.0.so.0")
            function = library.gst_video_overlay_set_window_handle
            function.argtypes = [ctypes.c_void_p, ctypes.c_size_t]; function.restype = None
            self._overlay_set_handle = function
        except (OSError, AttributeError):
            self._overlay_set_handle = None

    @staticmethod
    def _gpointer(element) -> int:
        api = ctypes.pythonapi; api.PyCapsule_GetPointer.restype = ctypes.c_void_p; api.PyCapsule_GetPointer.argtypes = [ctypes.py_object, ctypes.c_char_p]
        return int(api.PyCapsule_GetPointer(element.__gpointer__, None) or 0)

    def _set_overlay_handle(self, sink, handle: int) -> bool:
        if not sink or not handle or not self._overlay_set_handle: return False
        try:
            self._overlay_set_handle(self._gpointer(sink), handle); return True
        except (AttributeError, ctypes.ArgumentError, ValueError):
            return False

    def _sync_message(self, _bus, message, _data):
        if message.type == self.Gst.MessageType.ELEMENT and message.get_structure() and message.get_structure().get_name() == "prepare-window-handle" and self.window_handle:
            self._set_overlay_handle(message.src, self.window_handle)
        return self.Gst.BusSyncReply.PASS

    def _message(self, _bus, message) -> None:
        if message.type == self.Gst.MessageType.EOS and self.on_eos: self.on_eos()
        elif message.type == self.Gst.MessageType.ERROR and self.on_error:
            error, detail = message.parse_error()
            error_text = f"{error} {detail}".lower()
            if self.last_codec and any(token in error_text for token in ("decoder", "missing plug-in", "missing plugin", "not-negotiated")):
                self.on_error(unavailable_message(self.last_codec))
            else: self.on_error(f"{error}: {detail}")

    def set_video_widget(self, widget) -> None:
        self.video_widget = widget
        def attach(_widget) -> None:
            window = widget.get_window()
            xid = getattr(window, "get_xid", lambda: 0)() if window else 0
            self.window_handle = int(xid or 0)
            if self.pipeline and self.window_handle:
                sink = self.pipeline.get_property("video-sink")
                self._set_overlay_handle(sink, self.window_handle)
        widget.connect("realize", attach)
        if widget.get_realized(): attach(widget)

    def load(self, path: str | Path, subtitle: str | Path | None = None) -> bool:
        if not self.pipeline: return False
        self.last_codec = None
        value = str(path)
        if value.startswith(("http://", "https://")):
            from .radios import resolve_radio_playlist
            try: value = resolve_radio_playlist(value)
            except (OSError, ValueError): return False
            uri = value
        else:
            local = Path(value)
            if not local.is_file(): return False
            self.last_codec = inspect_video(local)
            if self.last_codec and not self.last_codec.available:
                if self.on_error: self.on_error(unavailable_message(self.last_codec))
                return False
            uri = local.resolve().as_uri()
        self.pipeline.set_state(self.Gst.State.NULL); self.pipeline.set_property("uri", uri)
        if subtitle:
            sub = Path(subtitle)
            if sub.is_file() and sub.suffix.lower() in {".srt", ".vtt", ".ass"}: self.pipeline.set_property("suburi", sub.resolve().as_uri())
        self.pipeline.set_state(self.Gst.State.PLAYING); return True

    def play(self) -> None:
        if self.pipeline: self.pipeline.set_state(self.Gst.State.PLAYING)
    def pause(self) -> None:
        if self.pipeline: self.pipeline.set_state(self.Gst.State.PAUSED)
    def stop(self) -> None:
        if self.pipeline: self.pipeline.set_state(self.Gst.State.NULL)
    def set_volume(self, volume: float) -> None:
        if self.pipeline: self.pipeline.set_property("volume", max(0.0, min(1.0, volume)))
    def set_position(self, seconds: float) -> None:
        if self.pipeline: self.pipeline.seek_simple(self.Gst.Format.TIME, self.Gst.SeekFlags.FLUSH | self.Gst.SeekFlags.KEY_UNIT, int(max(0, seconds) * self.Gst.SECOND))
    def set_rate(self, rate: float) -> None:
        if self.pipeline:
            position = self.pipeline.query_position(self.Gst.Format.TIME)[1]
            self.pipeline.seek(rate, self.Gst.Format.TIME, self.Gst.SeekFlags.FLUSH, self.Gst.SeekType.SET, position, self.Gst.SeekType.NONE, -1)
    def set_equalizer(self, preset: str) -> bool:
        from .equalizer import PRESETS
        if not self.pipeline or preset not in PRESETS: return False
        element = self.Gst.ElementFactory.make("equalizer-10bands", "equalizer")
        if not element: return False
        for index, value in enumerate(PRESETS[preset]): element.set_property(f"band{index}", value)
        self.pipeline.set_property("audio-filter", element); return True
    def close(self) -> None:
        self.stop()
        if self.pipeline: self.pipeline.get_bus().remove_signal_watch()
