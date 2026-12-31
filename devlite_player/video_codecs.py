from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path


DECODER_CANDIDATES: dict[str, tuple[str, ...]] = {
    "av1": ("av1dec", "dav1ddec", "avdec_av1", "vaav1dec", "nvav1dec"),
    "h264": ("avdec_h264", "openh264dec", "vah264dec", "nvh264dec"),
    "hevc": ("avdec_h265", "avdec_hevc", "vah265dec", "nvh265dec"),
    "vp8": ("vp8dec", "avdec_vp8", "vavp8dec"),
    "vp9": ("vp9dec", "avdec_vp9", "vavp9dec"),
}
HARDWARE_MARKERS = ("va", "nv", "v4l2", "qsv", "omx")


@dataclass(frozen=True)
class VideoCodecStatus:
    codec: str
    decoder: str | None
    hardware_decoder: str | None

    @property
    def available(self) -> bool:
        return self.decoder is not None


def probe_video_codec(path: Path) -> str | None:
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of", "json", str(path)],
            check=False, capture_output=True, text=True, timeout=5,
        )
        data = json.loads(result.stdout or "{}")
        streams = data.get("streams") or []
        return str(streams[0].get("codec_name", "")).lower() or None
    except (OSError, ValueError, subprocess.SubprocessError, IndexError, AttributeError):
        return None


def decoder_status(codec: str) -> VideoCodecStatus:
    try:
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst
        Gst.init(None)
        candidates = DECODER_CANDIDATES.get(codec, ())
        available = [name for name in candidates if Gst.ElementFactory.find(name)]
        hardware = [name for name in available if any(name.startswith(marker) for marker in HARDWARE_MARKERS)]
        return VideoCodecStatus(codec, available[0] if available else None, hardware[0] if hardware else None)
    except (ImportError, ValueError):
        return VideoCodecStatus(codec, None, None)


def inspect_video(path: Path) -> VideoCodecStatus | None:
    codec = probe_video_codec(path)
    return decoder_status(codec) if codec else None


def unavailable_message(status: VideoCodecStatus) -> str:
    return f"Não é possível reproduzir este vídeo: o decodificador GStreamer para {status.codec.upper()} não está disponível. Instale o pacote oficial gstreamer1.0-libav ou o plugin específico do codec; nenhum arquivo foi alterado."
