import asyncio
import time

import numpy as np

import companion.audio as a
from companion.jitter_buffer import AudioFrame
from companion.ws_server import WSServer, _clamp_volume
from companion import windows_volume as wv
import companion.main as m


def test_default_does_not_touch_byte_path(monkeypatch):
    e = a.AudioEngine()
    e._running = True
    e.on_tx_audio = lambda p: None
    e._emit_levels = lambda p, direction="tx": 0.0
    got = []
    e._handle_tx = lambda p, rms: got.append(p)

    def boom(*args, **kw):
        raise AssertionError("apply_gain called at 100%")

    monkeypatch.setattr(a, "apply_gain", boom)
    indata = np.arange(160, dtype=np.int16).reshape(-1, 1)
    e._input_callback(indata, 160, None, None)
    assert got == [a.lin2ulaw(indata.tobytes())]

    payload = a.lin2ulaw(indata.tobytes())
    e2 = a.AudioEngine()
    e2._emit_levels = lambda p, direction="tx": 0.0
    e2._jitter_buffer.push(AudioFrame(0, payload, time.monotonic(), 0))
    out = np.zeros((160, 1), dtype=np.int16)
    e2._output_callback(out, 160, None, None)
    assert out.tobytes() == np.frombuffer(
        a.ulaw2lin(payload), dtype=np.int16
    ).tobytes()


def test_clamp_and_dispatch():
    for raw, want in [
        (0, 0.0),
        (2, 2.0),
        (-1, 0.0),
        (99, 2.0),
        ("x", 1.0),
        (None, 1.0),
        (float("nan"), 1.0),
        (float("inf"), 2.0),
    ]:
        assert _clamp_volume(raw) == want

    server = WSServer()
    calls = []
    server.on_volume = lambda rx, tx: calls.append((rx, tx))
    for message, want in [
        ('{"type":"volume"}', (1.0, 1.0)),
        ('{"type":"volume","rx":-1,"tx":99}', (0.0, 2.0)),
        ('{"type":"volume","rx":"x","tx":null}', (1.0, 1.0)),
        ('{"type":"volume","rx":NaN,"tx":Infinity}', (1.0, 2.0)),
    ]:
        asyncio.run(server._handle_message(None, message))
        assert calls[-1] == want


def test_windows_volume_noop_and_clamp(monkeypatch):
    monkeypatch.setattr(wv, "_controls", lambda: None)
    assert wv.set_levels(0.5, 0.5) is False

    class Control:
        def __init__(self):
            self.values = []

        def SetMasterVolumeLevelScalar(self, value, context):
            self.values.append(value)

    mic, speaker = Control(), Control()
    monkeypatch.setattr(wv, "_controls", lambda: (mic, speaker))
    assert wv.set_levels(2, -1) is True
    assert (mic.values, speaker.values) == ([1.0], [0.0])
    assert wv.set_levels("x", 0.5) is False


def test_on_volume_os_then_software(monkeypatch):
    gains = []

    class Audio:
        def set_gain(self, rx, tx):
            gains.append((rx, tx))

    class App:
        audio = Audio()

    monkeypatch.setattr(
        m.windows_volume, "set_levels", lambda mic, speaker: True
    )
    m.CompanionApp._on_volume(App(), 0.5, 1.5)
    assert gains[-1] == (1.0, 1.5)

    monkeypatch.setattr(
        m.windows_volume, "set_levels", lambda mic, speaker: False
    )
    m.CompanionApp._on_volume(App(), 0.5, 1.5)
    assert gains[-1] == (0.5, 1.5)
