"""Stores passwords/API keys in Windows Credential Manager (via keyring).
Falls back to a local file in data/ only when no OS keyring is available."""
import json
import os

from .db import DATA_DIR

SERVICE = "JobHunter"
_FALLBACK = os.path.join(DATA_DIR, ".secrets.json")

try:
    import keyring
    from keyring.backends import fail as _fail
    _kr_ok = not isinstance(keyring.get_keyring(), _fail.Keyring)
    try:
        from keyring.backends import chainer
        if isinstance(keyring.get_keyring(), chainer.ChainerBackend) and not keyring.get_keyring().backends:
            _kr_ok = False
    except Exception:
        pass
except Exception:  # pragma: no cover
    keyring = None
    _kr_ok = False


def _load():
    try:
        with open(_FALLBACK, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save(d):
    with open(_FALLBACK, "w", encoding="utf-8") as f:
        json.dump(d, f)


def set_secret(name, value):
    if _kr_ok:
        try:
            if value:
                keyring.set_password(SERVICE, name, value)
            else:
                try:
                    keyring.delete_password(SERVICE, name)
                except Exception:
                    pass
            return
        except Exception:
            pass
    d = _load()
    if value:
        d[name] = value
    else:
        d.pop(name, None)
    _save(d)


def get_secret(name):
    if _kr_ok:
        try:
            v = keyring.get_password(SERVICE, name)
            if v:
                return v
        except Exception:
            pass
    return _load().get(name, "")


def backend_name():
    return "Windows Credential Manager" if _kr_ok else "local file"
