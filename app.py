"""Steal an Egg Server Hopper - public Roblox server browser.
Uses Roblox's public server-list API and opens servers in the official client.
No cookies, passwords, injectors, or exploits are used.
"""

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
MAX_RESULTS = 100                 # Maximum servers shown in the app
MAX_PAGES_PER_SEARCH = 4          # Search a few pages to find low-population servers
REQUEST_TIMEOUT = 15
REQUEST_INTERVAL = 2.5             # Avoid hammering Roblox's public endpoint
TARGET_COUNTS = (1, 2)

BG = "#0b1020"
PANEL = "#121a2d"
PANEL_2 = "#18233b"
TEXT = "#edf2ff"
MUTED = "#9aa9c4"
ACCENT = "#7c9cff"
GREEN = "#43d6a0"


class ServerHopper:
    def __init__(self, root):
        self.root = root
        self.root.title("Steal an Egg | Server Hopper")
        self.root.geometry("820x590")
        self.root.minsize(720, 520)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.events = queue.Queue()
        self.servers = []
        self.visited = set()
        self.current_job = False
        self.hotkey_listener = None
        self.status = tk.StringVar(value="Listo para buscar salas con 1 o 2 jugadores.")
        self.count_text = tk.StringVar(value="0 / 100")
        self.mode_text = tk.StringVar(value="FILTRO ACTIVO: 1–2 JUGADORES")
        self._setup_style()
        self._build_ui()
        self._start_hotkeys()
        self.root.after(120, self._process_events)

    def _setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", background=PANEL, foreground=TEXT,
                        fieldbackground=PANEL, borderwidth=0, rowheight=34,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=PANEL_2, foreground=MUTED,
                        relief="flat", borderwidth=0, font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#293b63")],
                  foreground=[("selected", "#ffffff")])
        style.map("Treeview.Heading", background=[("active", PANEL_2)])
        style.configure("Vertical.TScrollbar", background=PANEL_2,
                        troughcolor=PANEL, bordercolor=PANEL, arrowcolor=MUTED)

    def _label(self, parent, text="", **kwargs):
        return tk.Label(parent, text=text, bg=kwargs.pop("bg", PANEL),
                        fg=kwargs.pop("fg", TEXT), font=kwargs.pop("font", ("Segoe UI", 10)),
                        **kwargs)

    def _button(self, parent, text, command, primary=False):
        bg = ACCENT if primary else PANEL_2
        fg = "#071126" if primary else TEXT
        btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                        activebackground="#9bb2ff" if primary else "#263654",
                        activeforeground=fg, relief="flat", bd=0,
                        font=("Segoe UI", 10, "bold"), padx=16, pady=11,
                        cursor="hand2", disabledforeground="#66738c")
        return btn

    def _build_ui(self):
        page = tk.Frame(self.root, bg=BG, padx=24, pady=20)
        page.pack(fill="both", expand=True)

        header = tk.Frame(page, bg=BG)
        header.pack(fill="x")
        title_area = tk.Frame(header, bg=BG)
        title_area.pack(side="left", fill="x", expand=True)
        self._label(title_area, "STEAL AN EGG", bg=BG, fg=ACCENT,
                    font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self._label(title_area, "Server Hopper", bg=BG,
                    font=("Segoe UI", 23, "bold")).pack(anchor="w", pady=(1, 0))
        self._label(title_area, "Encuentra salas pequeñas y entra desde Roblox oficial.",
                    bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))
        self._label(header, "● ONLINE", bg=BG, fg=GREEN,
                    font=("Segoe UI", 9, "bold")).pack(side="right", anchor="n", pady=8)

        stats = tk.Frame(page, bg=BG)
        stats.pack(fill="x", pady=(20, 14))
        stat1 = tk.Frame(stats, bg=PANEL, padx=16, pady=12)
        stat1.pack(side="left", fill="x", expand=True, padx=(0, 7))
        self._label(stat1, "SERVIDORES ENCONTRADOS", fg=MUTED,
                    font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self._label(stat1, textvariable=self.count_text, fg=TEXT,
                    font=("Segoe UI", 20, "bold")).pack(anchor="w", pady=(3, 0))
        stat2 = tk.Frame(stats, bg=PANEL, padx=16, pady=12)
        stat2.pack(side="left", fill="x", expand=True, padx=(7, 0))
        self._label(stat2, "FILTRO DE JUGADORES", fg=MUTED,
                    font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self._label(stat2, "1 – 2 máximo", fg=GREEN,
                    font=("Segoe UI", 20, "bold")).pack(anchor="w", pady=(3, 0))

        actions = tk.Frame(page, bg=BG)
        actions.pack(fill="x", pady=(0, 14))
        self.search_btn = self._button(actions, "⌕  Buscar salas  ·  F7", self.search, True)
        self.search_btn.pack(side="left")
        self.hop_btn = self._button(actions, "⇄  Cambiar sala  ·  F8", self.hop)
        self.hop_btn.pack(side="left", padx=(9, 0))
        self.open_btn = self._button(actions, "Abrir seleccionada", self.open_selected)
        self.open_btn.pack(side="right")

        table_card = tk.Frame(page, bg=PANEL, padx=12, pady=12)
        table_card.pack(fill="both", expand=True)
        table_top = tk.Frame(table_card, bg=PANEL)
        table_top.pack(fill="x", pady=(0, 9))
        self._label(table_top, "SALAS DISPONIBLES", bg=PANEL,
                    font=("Segoe UI", 10, "bold")).pack(side="left")
        self._label(table_top, "Ordenadas: menos jugadores primero", bg=PANEL,
                    fg=MUTED, font=("Segoe UI", 9)).pack(side="right")

        table_frame = tk.Frame(table_card, bg=PANEL)
        table_frame.pack(fill="both", expand=True)
        columns = ("players", "capacity", "ping", "server")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)
        self.tree.heading("players", text="JUGADORES")
        self.tree.heading("capacity", text="CAPACIDAD")
        self.tree.heading("ping", text="PING")
        self.tree.heading("server", text="ID DEL SERVIDOR")
        self.tree.column("players", width=105, anchor="center")
        self.tree.column("capacity", width=105, anchor="center")
        self.tree.column("ping", width=90, anchor="center")
        self.tree.column("server", width=310, anchor="w")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _event: self.open_selected())

        footer = tk.Frame(page, bg=BG)
        footer.pack(fill="x", pady=(13, 0))
        self._label(footer, "●", bg=BG, fg=GREEN, font=("Segoe UI", 10, "bold")).pack(side="left")
        self._label(footer, textvariable=self.status, bg=BG, fg=MUTED,
                    font=("Segoe UI", 9), wraplength=650, justify="left").pack(side="left", padx=(7, 0))
        self._label(page, "F7 Buscar  ·  F8 Cambiar  ·  Doble clic para entrar",
                    bg=BG, fg="#687895", font=("Segoe UI", 8)).pack(anchor="e", pady=(8, 0))

    def _start_hotkeys(self):
        try:
            self.hotkey_listener = keyboard.GlobalHotKeys({
                "<f7>": lambda: self.events.put(("hotkey", "search")),
                "<f8>": lambda: self.events.put(("hotkey", "hop")),
            })
            self.hotkey_listener.start()
        except Exception:
            self.status.set("Atajos globales no disponibles; usa los botones de la ventana.")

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
        self.root.after(120, self._process_events)

    def _begin_job(self, message):
        if self.current_job:
            return False
        self.current_job = True
        self.search_btn.configure(state="disabled")
        self.hop_btn.configure(state="disabled")
        self.status.set(message)
        return True

    def search(self):
        if not self._begin_job("Buscando salas públicas con 1 o 2 jugadores..."):
            return
        threading.Thread(target=self._fetch_worker, daemon=True).start()

    def hop(self):
        if not self.servers:
            self.search()
            return
        candidates = [s for s in self.servers if s.get("id") not in self.visited]
        if not candidates:
            self.status.set("Ya visitaste los resultados. Pulsa Buscar para actualizar la lista.")
            return
        self._open_server(candidates[0])

    def _fetch_worker(self):
        try:
            found = []
            cursor = None
            session = requests.Session()
            session.headers.update({"User-Agent": "StealAnEggServerHopper/1.1"})
            for page in range(MAX_PAGES_PER_SEARCH):
                params = {"sortOrder": "Asc", "limit": 100}
                if cursor:
                    params["cursor"] = cursor
                response = session.get(API_URL, params=params, timeout=REQUEST_TIMEOUT)
                if response.status_code == 429:
                    retry = response.headers.get("Retry-After", "unos minutos")
                    raise RuntimeError(f"Roblox limitó temporalmente las consultas (429). Espera {retry} y vuelve a intentar.")
                response.raise_for_status()
                data = response.json()
                for server in data.get("data", []):
                    players = server.get("playing")
                    if server.get("id") and players in TARGET_COUNTS:
                        found.append(server)
                        if len(found) >= MAX_RESULTS:
                            break
                if len(found) >= MAX_RESULTS:
                    break
                cursor = data.get("nextPageCursor")
                if not cursor:
                    break
                if page < MAX_PAGES_PER_SEARCH - 1:
                    time.sleep(REQUEST_INTERVAL)

            found.sort(key=lambda s: (s.get("playing", 99), s.get("maxPlayers", 99)))
            found = found[:MAX_RESULTS]
            self.events.put(("results", found))
            if found:
                self.events.put(("status", f"Listo: {len(found)} salas con 1 o 2 jugadores. Máximo mostrado: 100."))
            else:
                self.events.put(("status", "No aparecieron salas con 1 o 2 jugadores en las páginas revisadas. Inténtalo más tarde."))
        except RuntimeError as exc:
            self.events.put(("status", str(exc)))
        except requests.RequestException as exc:
            self.events.put(("status", f"Error de conexión con Roblox: {exc}"))
        except (ValueError, KeyError) as exc:
            self.events.put(("status", f"Respuesta inesperada de Roblox: {exc}"))
        finally:
            self.events.put(("done", None))

    def _show_results(self, servers):
        self.servers = servers
        self.visited.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for server in servers:
            server_id = server["id"]
            self.tree.insert("", "end", iid=server_id,
                             values=(server.get("playing", "?"),
                                     server.get("maxPlayers", "?"),
                                     server.get("ping", "—"), server_id))
        self.count_text.set(f"{len(servers)} / 100")
        if servers:
            first = servers[0]["id"]
            self.tree.selection_set(first)
            self.tree.focus(first)

    def open_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Selecciona una sala", "Primero busca y selecciona una sala.")
            return
        server = next((s for s in self.servers if s.get("id") == selected[0]), None)
        if server:
            self._open_server(server)

    def _open_server(self, server):
        server_id = server.get("id")
        if not server_id:
            return
        self.visited.add(server_id)
        launch_uri = f"roblox://experiences/start?placeId={PLACE_ID}&gameInstanceId={server_id}"
        try:
            webbrowser.open(launch_uri)
            self.status.set(f"Abriendo sala con {server.get('playing', '?')} jugadores en Roblox oficial...")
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
    root = tk.Tk()
    ServerHopper(root)
    root.mainloop()
