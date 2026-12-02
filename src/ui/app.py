import tkinter as tk
from tkinter import ttk
from src.db import crear_tablas
from src.ui.inventario import PantallaInventario
from src.ui.ventas import PantallaVentas
from src.ui.fiado import PantallaFiado


class CajaFacilApp(tk.Tk):
    def __init__(self):
        super().__init__()
        crear_tablas()

        self.title("CajaFácil - Gestión de Negocio")
        self.geometry("920x560")
        self.minsize(780, 460)

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self._construir_pestanas()

    def _construir_pestanas(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_inventario = PantallaInventario(self.notebook)
        self.tab_ventas = PantallaVentas(self.notebook)
        self.tab_fiado = PantallaFiado(self.notebook)

        self.notebook.add(self.tab_inventario, text="  Inventario  ")
        self.notebook.add(self.tab_ventas, text="  Ventas  ")
        self.notebook.add(self.tab_fiado, text="  Fiado  ")

        for nombre in ["Gastos", "Resumen"]:
            frame = ttk.Frame(self.notebook, padding=20)
            ttk.Label(
                frame,
                text=f"Módulo de {nombre} (Próximamente)",
                font=("TkDefaultFont", 12, "italic"),
            ).pack(expand=True)
            self.notebook.add(frame, text=f"  {nombre}  ")

        self.notebook.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    def _al_cambiar_pestana(self, event):
        pestana_actual = self.notebook.select()
        if pestana_actual == str(self.tab_inventario):
            self.tab_inventario.cargar_productos()
        elif pestana_actual == str(self.tab_ventas):
            self.tab_ventas.recargar_catalogos()
        elif pestana_actual == str(self.tab_fiado):
            self.tab_fiado.cargar_datos()
