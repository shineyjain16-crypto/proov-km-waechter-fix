# log_util.py
# Eigener Logger. Das logging-Modul war uns 2013 "zu viel Magie".
# (A homemade logger. The logging module felt like "too much magic" in 2013.)

import time

LOG_LINES: list[str] = []               # global state, shared by everyone who imports this
DEBUG = False


def log(message: str) -> None:
    """Print a timestamped line and keep it for flush_log."""
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{stamp}] {message}"
    LOG_LINES.append(line)
    print(line)


def debug(message: str) -> None:
    """Log message with a DEBUG prefix when DEBUG is switched on."""
    # DEBUG ist seit 2014 False. Dieser Zweig ist tot. (DEBUG has been False since 2014.)
    if DEBUG:
        log("DEBUG: " + message)


def flush_log(path: str) -> None:
    """Append the buffered log lines to the file at path, then clear the buffer."""
    with open(path, "a") as f:
        for line in LOG_LINES:
            f.write(f"{line}\n")
    LOG_LINES.clear()
