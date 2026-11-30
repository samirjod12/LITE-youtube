#!/usr/bin/env python3
"""
YouTube TV Runner
-----------------
Opens https://www.youtube.com/tv ALWAYS with a Samsung Tizen TV user agent
and SAVES everything between runs (login, cookies, cache, window size).

Install:   pip install PySide6
Run:       python youtube_tv.py

Keys:
  F11            toggle fullscreen
  Esc            leave fullscreen (YouTube TV handles Esc/Back inside the page)
  Ctrl+R / F5    reload
  Ctrl+Shift+R   reload ignoring cache
  Ctrl+Q         quit
Arrow keys / Enter / Backspace work as on a TV remote.
"""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths, QUrl, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow

# ----------------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------------
APP_NAME = "YouTubeTV"
START_URL = "https://www.youtube.com/tv"
USER_AGENT = (
    "Mozilla/5.0 (SMART-TV; Linux; Tizen 10.0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) SamsungBrowser/9.0 Chrome/130.0.6723.116 "
    "TV Safari/537.36"
)

# Flags must be set BEFORE QApplication is created.
os.environ.setdefault(
    "QTWEBENGINE_CHROMIUM_FLAGS",
    "--autoplay-policy=no-user-gesture-required --ignore-gpu-blocklist "
    "--enable-gpu-rasterization",
)


def data_dir() -> Path:
    base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    path = Path(base or Path.home() / f".{APP_NAME}") / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


class TVPage(QWebEnginePage):
    """Keeps every navigation inside the same window (no popups)."""

    def createWindow(self, _type):
        return self  # open target=_blank links in the same view


class MainWindow(QMainWindow):
    def __init__(self, profile: QWebEngineProfile):
        super().__init__()
        self.setWindowTitle("YouTube TV")
        self.settings = QSettings(APP_NAME, "window")

        self.page = TVPage(profile, self)
        self.view = QWebEngineView(self)
        self.view.setPage(self.page)
        self.setCentralWidget(self.view)
        self.view.setStyleSheet("background:#000;")
        self.page.setBackgroundColor(Qt.black)

        s = self.page.settings()
        s.setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
        s.setAttribute(QWebEngineSettings.PlaybackRequiresUserGesture, False)
        s.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        s.setAttribute(QWebEngineSettings.LocalStorageEnabled, True)
        s.setAttribute(QWebEngineSettings.ScrollAnimatorEnabled, True)

        # Page video-fullscreen -> real window fullscreen
        self.page.fullScreenRequested.connect(self.on_fullscreen_request)

        self._add_actions()
        self._restore_window()

        self.view.setUrl(QUrl(START_URL))

    # -- actions / shortcuts --------------------------------------------------
    def _add_actions(self):
        def add(seq, fn):
            act = QAction(self)
            act.setShortcut(QKeySequence(seq))
            act.triggered.connect(fn)
            self.addAction(act)

        add("F11", self.toggle_fullscreen)
        add("Ctrl+R", self.view.reload)
        add("F5", self.view.reload)
        add("Ctrl+Shift+R",
            lambda: self.page.triggerAction(QWebEnginePage.ReloadAndBypassCache))
        add("Ctrl+Q", self.close)

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def on_fullscreen_request(self, request):
        request.accept()
        if request.toggleOn():
            self.showFullScreen()
        else:
            self.showNormal()

    # -- save / restore window ------------------------------------------------
    def _restore_window(self):
        geo = self.settings.value("geometry")
        if geo is not None:
            self.restoreGeometry(geo)
        else:
            self.resize(1280, 720)
        if self.settings.value("fullscreen", False, type=bool):
            self.showFullScreen()

    def closeEvent(self, event):
        self.settings.setValue("fullscreen", self.isFullScreen())
        if not self.isFullScreen():
            self.settings.setValue("geometry", self.saveGeometry())
        self.settings.sync()
        # Make sure cookies / session are flushed to disk
        self.page.profile().cookieStore()
        super().closeEvent(event)


def build_profile(parent) -> QWebEngineProfile:
    """Named profile = stored on disk, so login/cookies/cache are SAVED."""
    root = data_dir()
    profile = QWebEngineProfile(APP_NAME, parent)
    profile.setPersistentStoragePath(str(root / "storage"))
    profile.setCachePath(str(root / "cache"))
    profile.setPersistentCookiesPolicy(QWebEngineProfile.ForcePersistentCookies)
    profile.setHttpCacheType(QWebEngineProfile.DiskHttpCache)
    profile.setHttpCacheMaximumSize(512 * 1024 * 1024)  # 512 MB

    # ALWAYS use the Tizen TV user agent (HTTP header + navigator.userAgent)
    profile.setHttpUserAgent(USER_AGENT)
    profile.setHttpAcceptLanguage("en-US,en;q=0.9")
    return profile


def main():
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)

    profile = build_profile(app)
    win = MainWindow(profile)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
