"""JobHunter launcher.
  pythonw run.py            -> start in background (used at Windows sign-in) + tray icon
  pythonw run.py --open     -> start if needed and open the dashboard in your browser
"""
import os
import socket
import sys
import threading
import time
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PORT = int(os.environ.get("JOBHUNTER_PORT", "8765"))
URL = f"http://127.0.0.1:{PORT}"

# pythonw has no console: send output to a log file
if sys.stdout is None or sys.stderr is None or "--log" in sys.argv:
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    _f = open(os.path.join(HERE, "data", "jobhunter.log"), "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = _f


def already_running():
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1):
            return True
    except OSError:
        return False


def start_tray(stop):
    try:
        import pystray
        from PIL import Image, ImageDraw
    except Exception:
        return None
    from jobhunter import db, engine, notifier

    icon_png = os.path.join(HERE, "static", "icon.png")
    if os.path.isfile(icon_png):
        img = Image.open(icon_png).convert("RGBA").resize((64, 64), Image.LANCZOS)
    else:
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((4, 4, 60, 60), radius=14, fill=(39, 66, 200, 255))
        d.rectangle((18, 26, 46, 46), fill=(255, 255, 255, 255))
        d.rectangle((26, 20, 38, 26), outline=(255, 255, 255, 255), width=3)

    def toggle(icon, item):
        a = db.get_setting("automation")
        a["enabled"] = not a.get("enabled", True)
        db.set_setting("automation", a)

    def quit_app(icon, item):
        icon.stop()
        stop()

    menu = pystray.Menu(
        pystray.MenuItem("Open JobHunter", lambda i, it: webbrowser.open(URL), default=True),
        pystray.MenuItem("Search now", lambda i, it: engine.wake()),
        pystray.MenuItem("Paused", toggle, checked=lambda it: not db.get_setting("automation").get("enabled", True)),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", quit_app),
    )
    icon = pystray.Icon("JobHunter", img, "JobHunter - searching for jobs", menu)
    notifier.tray_icon = icon
    threading.Thread(target=icon.run, daemon=True).start()
    return icon


def main():
    open_ui = "--open" in sys.argv
    if already_running():
        if open_ui:
            webbrowser.open(URL)
        return
    import uvicorn
    from jobhunter import engine
    from jobhunter.server import app

    config = uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="warning", access_log=False)
    server = uvicorn.Server(config)

    def stop():
        server.should_exit = True

    if "--no-tray" not in sys.argv:
        start_tray(stop)
    engine.start()
    if open_ui:
        threading.Thread(target=lambda: (time.sleep(1.5), webbrowser.open(URL)), daemon=True).start()
    server.run()
    os._exit(0)


if __name__ == "__main__":
    main()
