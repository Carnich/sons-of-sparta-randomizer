"""The window of the randomizer: plain text in the console this program was started in. Closing that window ends everything in it. Without a console nothing is shown."""
import ctypes

try: _out = open("CONOUT$", "w", encoding="utf-8")
except OSError: _out = None


def title(text): ctypes.windll.kernel32.SetConsoleTitleW(text)


def say(text="", end="\n"):
    if _out:
        try: _out.write(text + end); _out.flush()
        except OSError: pass


def bar(done, of, text):
    """A progress bar that stays on its line until it is full."""
    full = 30 * done // of
    say(f"\r{text}  [{'#' * full}{'.' * (30 - full)}] {100 * done // of:>3} %", "\n" if done >= of else "")
