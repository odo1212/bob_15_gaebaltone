try:
    import winsound
except ImportError:
    winsound = None


def play_event(name: str):
    if winsound is None:
        return
    sound_map = {
        "catch": winsound.MB_OK,
        "bomb": winsound.MB_ICONHAND,
        "fever": winsound.MB_ICONEXCLAMATION,
        "unlock": winsound.MB_ICONASTERISK,
    }
    try:
        winsound.MessageBeep(sound_map.get(name, winsound.MB_OK))
    except RuntimeError:
        pass
