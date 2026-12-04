"""Windows notifications: through the tray icon if running, otherwise a PowerShell toast."""
import os
import subprocess

from . import db

tray_icon = None  # set by run.py
recent = []  # also shown in the web UI


def notify(title, message, url=""):
    recent.append({"ts": db.now_iso(), "title": title, "message": message, "url": url})
    del recent[:-50]
    if not db.get_setting("automation").get("notify", True):
        return
    try:
        if tray_icon is not None:
            tray_icon.notify(message[:250], title[:60])
            return
    except Exception:
        pass
    if os.name == "nt":
        t = title.replace("'", "''")[:60]
        m = message.replace("'", "''")[:250]
        ps = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
            "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
            f"$x.GetElementsByTagName('text').Item(0).AppendChild($x.CreateTextNode('{t}')) > $null;"
            f"$x.GetElementsByTagName('text').Item(1).AppendChild($x.CreateTextNode('{m}')) > $null;"
            "$n = [Windows.UI.Notifications.ToastNotification]::new($x);"
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('JobHunter').Show($n)"
        )
        try:
            subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                             creationflags=0x08000000)
        except Exception:
            pass
