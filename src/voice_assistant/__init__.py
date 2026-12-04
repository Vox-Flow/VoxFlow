"""VoxFlow — yerel, Türkçe, terminal tabanlı sesli bilgisayar asistanı.

Katmanlar: CLI -> AudioCapture -> SpeechRecognizer -> IntentInterpreter
-> DialogueManager -> CommandValidator -> ActionDispatcher -> Store -> Presenter.
"""

# Sürüm tek yerde tutulur: pyproject.toml. Elle yazılırsa ikisi ayrışır —
# nitekim 0.1.0'da kalıp CHANGELOG 0.9.0-rc derken bu oldu.
try:
    from importlib.metadata import version as _version

    __version__ = _version("voxflow")
except Exception:  # noqa: BLE001 - kurulu değilken (doğrudan kaynaktan koşarken)
    __version__ = "0.0.0+kaynak"
