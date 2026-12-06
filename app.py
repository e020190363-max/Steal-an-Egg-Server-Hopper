
"""
Steal an Egg Server Hopper
Windows desktop application for finding low-population public Roblox servers.
Uses Roblox's public API and the official Roblox client.
"""

import queue
import threading
import time
import webbrowser
import tkinter as tk

from tkinter import ttk, messagebox

import requests
from pynput import keyboard


# CONFIGURATION
PLACE_ID = "107778070777162"

API_URL = (
    f"https://games.roblox.com/v1/games/"
    f"{PLACE_ID}/servers/Public"
)

MAX_PAGES_PER_SEARCH = 3
REQUEST_TIMEOUT = 15
REQUEST_INTERVAL = 3

TARGET_COUNTS = (1, 2)


class ServerHopper:

    def __init__(self, root):

        self.root = root
        self.root.title("Steal an Egg Server Hopper")
        self.root.geometry("580x450")
        self.root.minsize(520, 400)

        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.events = queue.Queue()
        self.servers = []
        self.visited = set()

        self.current_job = False
        self.hotkey_listener = None

        self.status = tk.StringVar(
            value="Listo. Pulsa F7 para buscar servidores."
        )

        self.summary = tk.StringVar(
            value=f"Steal an Egg | ID: {PLACE_ID}"
        )

        self._build_ui()
        self._start_hotkeys()

        self.root.after(150, self._process_events)

    # INTERFACE

    def _build_ui(self):

        outer = ttk.Frame(self.root, padding=15)
        outer.pack(fill="both", expand=True)

        ttk.Label(
            outer,
            text="Steal an Egg Server Hopper",
            font=("Segoe UI", 17, "bold")
        ).pack(anchor="w")

        ttk.Label(
            outer,
            textvariable=self.summary
        ).pack(anchor="w", pady=(4, 15))

        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(0, 12))

        self.search_btn = ttk.Button(
            controls,
            text="Buscar (F7)",
            command=self.search
        )
        self.search_btn.pack(side="left")

        self.hop_btn = ttk.Button(
            controls,
            text="Cambiar servidor (F8)",
            command=self.hop,
            state="disabled"
        )
        self.hop_btn.pack(side="left", padx=8)

        ttk.Button(
            controls,
            text="Abrir seleccionado",
            command=self.open_selected
        ).pack(side="left")

        ttk.Label(
            outer,
            text="Servidores encontrados:",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        columns = ("players", "capacity", "ping")

        self.tree = ttk.Treeview(
            outer,
            columns=columns,
            show="headings",
            height=11
        )

        self.tree.heading("players", text="Jugadores")
        self.tree.heading("capacity", text="Capacidad")
        self.tree.heading("ping", text="Ping")

        self.tree.column(
            "players", width=120, anchor="center"
        )

        self.tree.column(
            "capacity", width=120, anchor="center"
        )

        self.tree.column(
            "ping", width=100, anchor="center"
        )

        self.tree.pack(
            fill="both",
            expand=True,
            pady=(7, 10)
        )

        self.tree.bind(
            "<Double-1>",
            lambda event: self.open_selected()
        )

        ttk.Label(
            outer,
            textvariable=self.status,
            wraplength=520
        ).pack(anchor="w")

        ttk.Label(
            outer,
            text="F7: Buscar | F8: Cambiar servidor",
            foreground="#666"
        ).pack(anchor="w", pady=(8, 0))

    # KEYBOARD SHORTCUTS

    def _start_hotkeys(self):

        try:

            self.hotkey_listener = keyboard.GlobalHotKeys({

                "<f7>": lambda: self.events.put(
                    ("hotkey", "search")
                ),

                "<f8>": lambda: self.events.put(
                    ("hotkey", "hop")
                )

            })

            self.hotkey_listener.start()

        except Exception as exc:

            self.status.set(
                f"Atajos no disponibles: {exc}"
            )

    # EVENT PROCESSING

    def _process_events(self):

        try:

            while True:

                kind, payload = self.events.get_nowait()

                if kind == "hotkey":

                    if payload == "search":
                        self.search()

                    elif payload == "hop":
                        self.hop()

                elif kind == "status":

                    self.status.set(payload)

                elif kind == "results":

                    self._show_results(payload)

                elif kind == "done":

                    self.current_job = False

                    self.search_btn.configure(
                        state="normal"
                    )

                    self.hop_btn.configure(
                        state="normal" if self.servers
                        else "disabled"
                    )

        except queue.Empty:
            pass

        self.root.after(150, self._process_events)

    # JOB CONTROL

    def _begin_job(self, message):

        if self.current_job:
            return False

        self.current_job = True

        self.search_btn.configure(
            state="disabled"
        )

        self.hop_btn.configure(
            state="disabled"
        )

        self.status.set(message)

        return True

    # SEARCH

    def search(self):

        if not self._begin_job(
            "Buscando servidores públicos..."
        ):
            return

        threading.Thread(
            target=self._fetch_worker,
            daemon=True
        ).start()

    def _fetch_worker(self):

        found = []

        try:

            cursor = None

            session = requests.Session()

            session.headers.update({
                "User-Agent": "StealAnEggServerHopper/1.0"
            })

            for page in range(MAX_PAGES_PER_SEARCH):

                params = {
                    "sortOrder": "Asc",
                    "limit": 100
                }

                if cursor:
                    params["cursor"] = cursor

                self.events.put((
                    "status",
                    f"Consultando página {page + 1} "
                    f"de {MAX_PAGES_PER_SEARCH}..."
                ))

                response = session.get(
                    API_URL,
                    params=params,
                    timeout=REQUEST_TIMEOUT
                )

                # RESPECT ROBLOX RATE LIMITS

                if response.status_code == 429:

                    retry_after = response.headers.get(
                        "Retry-After"
                    )

                    if retry_after:

                        message = (
                            "Roblox está limitando las consultas. "
                            f"Espera al menos {retry_after} segundos "
                            "antes de volver a buscar."
                        )

                    else:

                        message = (
                            "Roblox respondió 429: demasiadas "
                            "solicitudes. Espera unos minutos "
                            "antes de volver a buscar."
                        )

                    self.events.put(("status", message))
                    return

                response.raise_for_status()

                data = response.json()

                for server in data.get("data", []):

                    server_id = server.get("id")
                    playing = server.get("playing")
                    maximum = server.get("maxPlayers")

                    if not server_id:
                        continue

                    if playing is None:
                        continue

                    # EXCLUDE FULL SERVERS

                    if maximum is not None:

                        if playing >= maximum:
                            continue

                    found.append(server)

                cursor = data.get("nextPageCursor")

                if not cursor:
                    break

                # SLOWER REQUEST FREQUENCY

                if page < MAX_PAGES_PER_SEARCH - 1:
                    time.sleep(REQUEST_INTERVAL)

            # PRIORITIZE 1-2 PLAYER SERVERS

            found.sort(
                key=lambda server: (
                    0 if server.get("playing")
                    in TARGET_COUNTS else 1,

                    server.get("playing", 999999),

                    server.get("maxPlayers", 999999)
                )
            )

            self.events.put(("results", found))

            if found:

                self.events.put((
                    "status",
                    f"Encontrados {len(found)} servidores. "
                    "Se priorizan los de 1 o 2 jugadores."
                ))

            else:

                self.events.put((
                    "status",
                    "No se encontraron servidores disponibles."
                ))

        except requests.Timeout:

            self.events.put((
                "status",
                "Tiempo de espera agotado. Inténtalo más tarde."
            ))

        except requests.HTTPError as exc:

            self.events.put((
                "status",
                f"Error HTTP de Roblox: {exc}"
            ))

        except requests.RequestException as exc:

            self.events.put((
                "status",
                f"Error de conexión: {exc}"
            ))

        except (ValueError, KeyError) as exc:

            self.events.put((
                "status",
                f"Respuesta inesperada: {exc}"
            ))

        finally:

            self.events.put(("done", None))

    # DISPLAY RESULTS

    def _show_results(self, servers):

        self.servers = servers
        self.visited.clear()

        for item in self.tree.get_children():
            self.tree.delete(item)

        for server in servers:

            server_id = server["id"]

            self.tree.insert(
                "",
                "end",
                iid=server_id,
                values=(
                    server.get("playing", "?"),
                    server.get("maxPlayers", "?"),
                    server.get("ping", "—")
                )
            )

        if servers:

            first = servers[0]["id"]

            self.tree.selection_set(first)
            self.tree.focus(first)

    # CHANGE SERVER

    def hop(self):

        if self.current_job:
            return

        if not self.servers:

            self.search()
            return

        candidates = [

            server for server in self.servers

            if server.get("id") not in self.visited

        ]

        if not candidates:

            self.status.set(
                "Ya probaste todos los servidores encontrados. "
                "Pulsa F7 para actualizar la búsqueda."
            )

            return

        self._open_server(candidates[0])

    # OPEN SERVER

    def open_selected(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showinfo(
                "Selecciona un servidor",
                "Primero busca y selecciona un servidor."
            )

            return

        server = next(
            (
                item for item in self.servers
                if item.get("id") == selected[0]
            ),
            None
        )

        if server:
            self._open_server(server)

    def _open_server(self, server):

        server_id = server.get("id")

        if not server_id:
            return

        self.visited.add(server_id)

        launch_uri = (
            "roblox://experiences/start?"
            f"placeId={PLACE_ID}"
            f"&gameInstanceId={server_id}"
        )

        try:

            opened = webbrowser.open(launch_uri)

            if opened:

                self.status.set(
                    f"Abriendo servidor con "
                    f"{server.get('playing', '?')} jugadores. "
                    "Confirma la apertura de Roblox si te lo solicita."
                )

            else:

                self.status.set(
                    "No se pudo abrir el enlace de Roblox."
                )

        except Exception as exc:

            self.status.set(
                f"Error al abrir Roblox: {exc}"
            )

    # CLOSE

    def close(self):

        try:

            if self.hotkey_listener:
                self.hotkey_listener.stop()

        except Exception:
            pass

        self.root.destroy()


# START APPLICATION

if __name__ == "__main__":

    app_root = tk.Tk()

    try:
        ttk.Style().theme_use("vista")

    except tk.TclError:
        pass

    ServerHopper(app_root)

    app_root.mainloop()
