# LITE-youtube

Runs `https://www.youtube.com/tv` in a desktop window with a fixed Samsung Tizen TV user agent. Login, cookies, cache and window size are saved between runs.

## Run
```
pip install -r requirements.txt
python youtube_tv.py
```

## Keys
F11 fullscreen · Esc leave fullscreen · Ctrl+R / F5 reload · Ctrl+Shift+R hard reload · Ctrl+Q quit

## Windows build
Every push builds `YouTubeTV-windows.zip` via GitHub Actions (Actions tab → latest run → Artifacts). Pushing a tag like `v1.0` also publishes it as a Release.
