"""
FM27 Assistant - Folder Watcher
Monitora a pasta de importações (fm27-assistant/imports).
Assim que você salvar o arquivo HTML do FM lá, o app detecta e atualiza na hora!
"""

import os
import time
import threading

WATCH_DIR = os.path.join(os.path.dirname(__file__), "..", "imports")
os.makedirs(WATCH_DIR, exist_ok=True)

class FolderWatcher:
    def __init__(self, on_new_file_callback):
        self.watch_dir = os.path.abspath(WATCH_DIR)
        self.on_new_file = on_new_file_callback
        self.last_mtime = 0
        self.latest_file = None
        self.running = False

    def start(self):
        self.running = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def _loop(self):
        while self.running:
            try:
                files = [os.path.join(self.watch_dir, f) for f in os.listdir(self.watch_dir) if f.endswith(('.html', '.htm', '.rtf'))]
                if files:
                    # Pega o arquivo mais recente
                    newest = max(files, key=os.path.getmtime)
                    mtime = os.path.getmtime(newest)
                    if mtime > self.last_mtime:
                        self.last_mtime = mtime
                        self.latest_file = newest
                        self.on_new_file(newest)
            except Exception as e:
                pass
            time.sleep(1.5)

    def stop(self):
        self.running = False
