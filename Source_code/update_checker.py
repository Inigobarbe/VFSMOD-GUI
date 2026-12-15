# -*- coding: utf-8 -*-
"""Checks GitHub for a newer VFSMOD GUI release and shows a small, clickable
notice in the status bar of the main window. Any failure (no internet, proxy,
rate limit...) is ignored silently: the check must never bother the user."""

import json
import platform
import ssl
import sys
import urllib.request

from PyQt5.QtCore import QThread, QUrl, pyqtSignal, Qt
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import QLabel

from version import VERSION

REPO = "Inigobarbe/VFSMOD-GUI"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases/latest"


def parse_version(text):
    """'v2026.12.15.3' -> (2026, 12, 15, 3). None if it is not a version."""
    try:
        return tuple(int(p) for p in text.lstrip("vV").split("."))
    except (AttributeError, ValueError):
        return None


def installer_name():
    if sys.platform.startswith("win"):
        return "vfsmod_gui_setup.exe"
    if sys.platform == "darwin":
        return "vfsmod_gui_macos_arm64.pkg" if platform.machine() == "arm64" else "vfsmod_gui_macos_intel.pkg"
    return None


def ssl_context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


class UpdateChecker(QThread):
    # (new version, download url)
    update_available = pyqtSignal(str, str)

    def run(self):
        try:
            current = parse_version(VERSION)
            if current is None:  # running from source
                return
            req = urllib.request.Request(API_URL, headers={"Accept": "application/vnd.github+json",
                                                           "User-Agent": "vfsmod-gui"})
            with urllib.request.urlopen(req, timeout=8, context=ssl_context()) as r:
                data = json.load(r)
            latest = parse_version(data.get("tag_name", ""))
            if latest is None or latest <= current:
                return
            url = data.get("html_url") or RELEASES_URL
            wanted = installer_name()
            for asset in data.get("assets", []):
                if asset.get("name") == wanted:
                    url = asset["browser_download_url"]
                    break
            self.update_available.emit(data["tag_name"].lstrip("vV"), url)
        except Exception:
            pass


def start_update_check(main_window):
    """Starts the check in the background; if there is a newer version a small
    link appears at the bottom right of main_window (a QMainWindow)."""
    checker = UpdateChecker(main_window)

    def show_notice(new_version, url):
        label = QLabel(f'<a href="{url}">New version {new_version} available - click to download</a>')
        label.setTextFormat(Qt.RichText)
        label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        label.setOpenExternalLinks(False)
        label.linkActivated.connect(lambda link: QDesktopServices.openUrl(QUrl(link)))
        label.setToolTip(f"Installed version: {VERSION}")
        label.setStyleSheet("padding: 0 6px;")
        main_window.statusBar().addPermanentWidget(label)

    checker.update_available.connect(show_notice)
    main_window._update_checker = checker  # keep a reference while it runs
    checker.start()
