"""
Steal an Egg Server Hopper
A small Windows desktop helper that discovers low-population public Roblox servers
using Roblox's public server-list API and opens the selected server in the official client.

No browser extension, injector, exploit, cookie, or Roblox password is used.
"""
import json
import queue
import threading
import time
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox

import requests
from pynput import keyboard

PLACE_ID = "107778070777162"
API_URL = f"https://games.roblox.com/v1/games/{PLACE_ID}/servers/Public"
MAX_PAGES_PER_SEARCH = 8
REQUEST_TIMEOUT = 12
TARGET_COUNTS = (1, 2)


class ServerHopper:
    def __init__(self, root):
        self.root = root
        self.root.title("Steal an Egg Server Hopper")
        self.root.geometry("560x430")
        self.root.minsize(520, 390)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.events = queue.Queue()
        self.servers = []
        self.visited = set()
        self.current_job = False
        self.hotkey_listener = None
        self.status = tk.StringVar(value="Listo. Pulsa F7 para buscar servidores.")
        self.summary = tk.StringVar(value="Juego: Steal an Egg  |  ID: " + PLACE_ID)
        self._build_ui()
        self._start_hotkeys()
        self.root.after(150, self._process_events)

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="Steal an Egg Server Hopper",
                  font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(outer, textvariable=self.summary).pack(anchor="w", pady=(3, 12))

        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(0, 10))
        self.search_btn = ttk.Button(controls, text="Buscar (F7)", command=self.search)
        self.search_btn.pack(side="left")
        self.hop_btn = ttk.Button(controls, text="Cambiar servidor (F8)",
                                  command=self.hop, state="disabled")
        self.hop_btn.pack(side="left", padx=8)
        ttk.Button(controls, text="Abrir servidor seleccionado",
                   command=self.open_selected).pack(side="left")

        ttk.Label(outer, text="Servidores encontrados (menos jugadores primero):",
                  font=("Segoe UI", 10, "bold")).pack(anchor="w")
        columns = ("players", "capacity", "ping")
        self.tree = ttk.Treeview(outer, columns=columns, show="headings", height=10)
        self.tree.heading("players", text="Jugadores")
        self.tree.heading("capacity", text="Capacidad")
        self.tree.heading("ping", text="Ping")
        self.tree.column("players", width=110, anchor="center")
        self.tree.column("capacity", width=110, anchor="center")
        self.tree.column("ping", width=100, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=(5, 8))
        self.tree.bind("<Double-1>", lambda _e: self.open_selected())

        ttk.Label(outer, textvariable=self.status, wraplength=510).pack(anchor="w")
        ttk.Label(outer,
                  text="Atajos globales: F7 buscar  •  F8 cambiar de servidor",
                  foreground="#555").pack(anchor="w", pady=(7, 0))

    def _start_hotkeys(self):
        try:
            self.hotkey_listener = keyboard.GlobalHotKeys({
                "<f7>": lambda: self.events.put(("hotkey", "search")),
                "<f8>": lambda: self.events.put(("hotkey", "hop")),
            })
            self.hotkey_listener.start()
        except Exception as exc:
            self.status.set(f"No se pudieron activar los atajos globales: {exc}")

    def _process_events(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "hotkey":
                    self.search() if payload == "search" else self.hop()
                elif kind == "status":
                    self.status.set(payload)
                elif kind == "results":
                    self._show_results(payload)
                elif kind == "done":
                    self.current_job = False
                    self.search_btn.configure(state="normal")
                    self.hop_btn.configure(state="normal" if self.servers else "disabled")
        except queue.Empty:
            pass
        self.root.after(150, self._process_events)

    def _begin_job(self, message):
        if self.current_job:
            return False
        self.current_job = True
        self.search_btn.configure(state="disabled")
        self.hop_btn.configure(state="disabled")
        self.status.set(message)
        return True

    def search(self):
        if not self._begin_job("Buscando servidores públicos..."):
            return
        threading.Thread(target=self._fetch_worker, daemon=True).start()

    def hop(self):
        if not self.servers:
            self.search()
            return
        # Pick a different, low-population server from the latest search.
        candidates = [s for s in self.servers if s.get("id") not in self.visited]
        if not candidates:
            self.events.put(("status", "Ya se probaron los servidores encontrados. Pulsa F7 para actualizar."))
            return
        self._open_server(candidates[0])

    def _fetch_worker(self):
        try:
            found = []
            cursor = None
            session = requests.Session()
            session.headers.update({"User-Agent": "StealAnEggServerHopper/1.0"})
            for page in range(MAX_PAGES_PER_SEARCH):
                params = {"sortOrder": "Asc", "limit": 100}
                if cursor:
                    params["cursor"] = cursor
                response = session.get(API_URL, params=params, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                data = response.json()
                for server in data.get("data", []):
                    if server.get("id") and server.get("playing") is not None:
                        found.append(server)
                cursor = data.get("nextPageCursor")
                if not cursor:
                    break
                # Be polite to the public endpoint.
                time.sleep(0.15)

            # Prefer 1-2 players, then the smallest non-full populations.
            found.sort(key=lambda s: (
                0 if s.get("playing") in TARGET_COUNTS else 1,
                s.get("playing", 10**9),
                s.get("maxPlayers", 10**9)
            ))
            self.events.put(("results", found))
            if found:
                self.events.put(("status", f"Se encontraron {len(found)} servidores. Se priorizan salas de 1 o 2 jugadores."))
            else:
                self.events.put(("status", "No se encontraron servidores públicos en esta búsqueda."))
        except requests.HTTPError as exc:
            self.events.put(("status", f"Roblox rechazó la consulta ({exc}). Inténtalo más tarde."))
        except requests.RequestException as exc:
            self.events.put(("status", f"Error de conexión: {exc}"))
        except (ValueError, KeyError) as exc:
            self.events.put(("status", f"Respuesta inesperada de Roblox: {exc}"))
        finally:
            self.events.put(("done", None))

    def _show_results(self, servers):
        self.servers = servers
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.visited.clear()
        for server in servers:
            self.tree.insert("", "end", iid=server["id"],
                             values=(server.get("playing", "?"),
                                     server.get("maxPlayers", "?"),
                                     server.get("ping", "—")))
        if servers:
            first = servers[0]["id"]
            self.tree.selection_set(first)
            self.tree.focus(first)

    def open_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Selecciona un servidor",
                                "Primero busca y selecciona un servidor.")
            return
        server = next((s for s in self.servers if s.get("id") == selected[0]), None)
        if server:
            self._open_server(server)

    def _open_server(self, server):
        server_id = server.get("id")
        if not server_id:
            return
        self.visited.add(server_id)
        # Official Roblox protocol; launches the Roblox desktop client if installed.
        launch_uri = f"roblox://experiences/start?placeId={PLACE_ID}&gameInstanceId={server_id}"
        try:
            webbrowser.open(launch_uri)
            self.status.set(
                f"Abriendo servidor ({server.get('playing', '?')} jugadores). "
                "Roblox puede pedir confirmación para abrir su aplicación."
            )
        except Exception as exc:
            self.status.set(f"No se pudo abrir Roblox: {exc}")

    def close(self):
        try:
            if self.hotkey_listener:
                self.hotkey_listener.stop()
        except Exception:
            pass
        self.root.destroy()


if __name__ == "__main__":
    app_root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    ServerHopper(app_root)
    app_root.mainloop()
