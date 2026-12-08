"""Small audio helpers of the TTS adapters: duration of an MP3 or WAV file, WAV from PCM.

No codec: the MP3 duration is the sum of its frames (MPEG-1/2/2.5 layer III headers, ID3v2
tag skipped), the WAV duration comes from its header.
"""

import struct

# kbit/s by version (MPEG-1 / MPEG-2 and 2.5) and bitrate index, layer III
_BITRATES = {
    1: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0),
    2: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0),
}
_RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}


def _skip_id3(data: bytes) -> int:
    if len(data) >= 10 and data[:3] == b"ID3":
        size = 0
        for b in data[6:10]:
            size = (size << 7) | (b & 0x7F)
        return 10 + size
    return 0


def mp3_duration(data: bytes) -> float:
    """Seconds of an MP3 file (0 when no frame is found)."""
    pos = _skip_id3(data)
    seconds = 0.0
    while pos + 4 <= len(data):
        h = data[pos : pos + 4]
        if h[0] != 0xFF or (h[1] & 0xE0) != 0xE0:
            pos += 1
            continue
        version_bits = (h[1] >> 3) & 0x3  # 3: MPEG-1, 2: MPEG-2, 0: MPEG-2.5
        layer_bits = (h[1] >> 1) & 0x3  # 1: layer III
        bitrate_idx = (h[2] >> 4) & 0xF
        rate_idx = (h[2] >> 2) & 0x3
        if version_bits == 1 or layer_bits != 1 or rate_idx == 3:
            pos += 1
            continue
        kbps = _BITRATES[1 if version_bits == 3 else 2][bitrate_idx]
        if kbps == 0:
            pos += 1
            continue
        rate = _RATES[version_bits][rate_idx]
        padding = (h[2] >> 1) & 0x1
        samples = 1152 if version_bits == 3 else 576
        length = samples // 8 * kbps * 1000 // rate + padding
        seconds += samples / rate
        pos += max(length, 1)
    return seconds


def mp3_silence(like: bytes, seconds: float) -> bytes:
    """SN1: `seconds` of silent MP3 frames with the format of the file `like` (same version,
    bitrate and rate: they can be put between two files of that voice); empty when `like` has
    no frame. A frame whose side information and data are zeros decodes as silence."""
    pos = _skip_id3(like)
    while pos + 4 <= len(like):
        h = like[pos : pos + 4]
        version_bits, layer_bits = (h[1] >> 3) & 0x3, (h[1] >> 1) & 0x3
        kbps_idx, rate_idx = (h[2] >> 4) & 0xF, (h[2] >> 2) & 0x3
        valid = h[0] == 0xFF and (h[1] & 0xE0) == 0xE0 and version_bits != 1
        if not valid or layer_bits != 1 or rate_idx == 3:
            pos += 1
            continue
        kbps = _BITRATES[1 if version_bits == 3 else 2][kbps_idx]
        if kbps == 0:
            pos += 1
            continue
        rate = _RATES[version_bits][rate_idx]
        samples = 1152 if version_bits == 3 else 576
        length = samples // 8 * kbps * 1000 // rate
        header = bytes([h[0], h[1] | 0x01, h[2] & 0xFD, h[3]])  # no CRC, no padding
        frame = header + b"\x00" * (length - 4)
        return frame * max(1, round(seconds * rate / samples))
    return b""


def wav_duration(data: bytes) -> float:
    """Seconds of a PCM WAV file (0 when the header is not understood)."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return 0.0
    pos = 12
    byte_rate = 0
    while pos + 8 <= len(data):
        chunk, size = data[pos : pos + 4], struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        if chunk == b"fmt ":
            byte_rate = struct.unpack("<I", data[pos + 16 : pos + 20])[0]
        elif chunk == b"data":
            size = min(size, len(data) - pos - 8)  # streamed WAV: size may be 0xFFFFFFFF
            return size / byte_rate if byte_rate else 0.0
        pos += 8 + size + (size & 1)
    return 0.0


def wav_from_pcm(pcm: bytes, rate: int = 24000, channels: int = 1, bits: int = 16) -> bytes:
    """A WAV file around raw little-endian PCM."""
    block = channels * bits // 8
    header = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, rate, rate * block, block, bits)
    return header + b"data" + struct.pack("<I", len(pcm)) + pcm


def duration_of(data: bytes, mime_type: str) -> float:
    if "wav" in mime_type:
        return wav_duration(data)
    if "mpeg" in mime_type or "mp3" in mime_type:
        return mp3_duration(data)
    return 0.0


def silent_wav(seconds: float, rate: int = 8000) -> bytes:
    """Silence (tests and simulated runs: a real file the browser can play)."""
    return wav_from_pcm(b"\x00\x00" * int(seconds * rate), rate=rate)
