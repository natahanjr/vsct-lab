#!/usr/bin/env python3
"""Send a literal string as keystrokes to a libvirt domain (US keyboard layout).

Needed for lab bring-up when a guest has no network access yet (e.g. Windows
OOBE screens) — navigation and text entry happen over virsh send-key only.

Usage:
  python3 send-keys.py win-ep-1 "net user labadmin LabAdmin#2026 /add"
  python3 send-keys.py win-ep-1 "{ESC}{TAB}Text{ENTER}" --delay 0.2
  python3 send-keys.py win-ep-1 "{SHIFT+F10}"

{NAME} specials: ENTER TAB ESC BACKSPACE F10 DOWN UP LEFT RIGHT HOME END
SPACE, and the chord SHIFT+F10. Literal braces are not supported (never needed
here). Shifted symbols are sent as KEY_LEFTSHIFT chords automatically.
"""
import argparse
import shlex
import subprocess
import sys
import time

URI = "qemu:///system"

SHIFTED = {
    "!": "KEY_1", "@": "KEY_2", "#": "KEY_3", "$": "KEY_4", "%": "KEY_5",
    "^": "KEY_6", "&": "KEY_7", "*": "KEY_8", "(": "KEY_9", ")": "KEY_0",
    "_": "KEY_MINUS", "+": "KEY_EQUAL", "|": "KEY_BACKSLASH",
    ":": "KEY_SEMICOLON", '"': "KEY_APOSTROPHE",
    "<": "KEY_COMMA", ">": "KEY_DOT", "?": "KEY_SLASH", "~": "KEY_GRAVE",
}
UNSHIFTED = {
    " ": "KEY_SPACE", "-": "KEY_MINUS", "=": "KEY_EQUAL",
    "[": "KEY_LEFTBRACE", "]": "KEY_RIGHTBRACE", "\\": "KEY_BACKSLASH",
    ";": "KEY_SEMICOLON", "'": "KEY_APOSTROPHE",
    ",": "KEY_COMMA", ".": "KEY_DOT", "/": "KEY_SLASH", "`": "KEY_GRAVE",
}
SPECIAL = {
    "ENTER": ["KEY_ENTER"], "TAB": ["KEY_TAB"], "ESC": ["KEY_ESC"],
    "BACKSPACE": ["KEY_BACKSPACE"], "F10": ["KEY_F10"],
    "DOWN": ["KEY_DOWN"], "UP": ["KEY_UP"], "LEFT": ["KEY_LEFT"],
    "RIGHT": ["KEY_RIGHT"], "HOME": ["KEY_HOME"], "END": ["KEY_END"],
    "SPACE": ["KEY_SPACE"], "SHIFT+F10": ["KEY_LEFTSHIFT", "KEY_F10"],
    "ALT+TAB": ["KEY_LEFTALT", "KEY_TAB"], "ALT+ESC": ["KEY_LEFTALT", "KEY_ESC"],
    "WIN+R": ["KEY_LEFTMETA", "KEY_R"], "WIN+E": ["KEY_LEFTMETA", "KEY_E"],
    "WIN+D": ["KEY_LEFTMETA", "KEY_D"], "ALT+F4": ["KEY_LEFTALT", "KEY_F4"],
}


def keycodes(ch):
    if "a" <= ch <= "z":
        return [f"KEY_{ch.upper()}"]
    if "A" <= ch <= "Z":
        return ["KEY_LEFTSHIFT", f"KEY_{ch.upper()}"]
    if "0" <= ch <= "9":
        return [f"KEY_{ch}"]
    if ch in SHIFTED:
        return ["KEY_LEFTSHIFT", SHIFTED[ch]]
    if ch in UNSHIFTED:
        return [UNSHIFTED[ch]]
    raise ValueError(f"no key mapping for {ch!r} (US layout only)")


def send(domain, codes, delay):
    cmd = "virsh -c %s send-key %s %s" % (
        shlex.quote(URI), shlex.quote(domain), " ".join(codes))
    r = subprocess.run(["sg", "libvirt", "-c", cmd],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"send-key failed: {r.stderr.strip()}")
    time.sleep(delay)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain")
    ap.add_argument("text")
    ap.add_argument("--delay", type=float, default=0.15,
                    help="seconds between keystrokes (default 0.15)")
    a = ap.parse_args()

    text, i = a.text, 0
    while i < len(text):
        ch = text[i]
        if ch == "{":
            j = text.find("}", i)
            if j == -1:
                sys.exit("unterminated { in text")
            name = text[i + 1:j].upper()
            if name not in SPECIAL:
                sys.exit(f"unknown special {{{name}}}")
            send(a.domain, SPECIAL[name], a.delay)
            i = j + 1
            continue
        send(a.domain, keycodes(ch), a.delay)
        i += 1
    print(f"sent {len(text)} chars to {a.domain}")


if __name__ == "__main__":
    main()
