import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from src.db import crear_tablas, respaldar_bd, restaurar_bd
from src.ui.inventario import PantallaInventario
from src.ui.ventas import PantallaVentas
from src.ui.fiado import PantallaFiado
from src.ui.gastos import PantallaGastos
from src.ui.resumen import PantallaResumen


class CajaFacilApp(tk.Tk):
    def __init__(self):
        super().__init__()
        crear_tablas()

        self.title("CajaFácil - Gestión de Negocio")
        self.geometry("980x600")
        self.minsize(840, 500)

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self._construir_barra_superior()
        self._construir_pestanas()

    def _construir_barra_superior(self):
        top = ttk.Frame(self, padding=(12, 8, 12, 0))
        top.pack(fill="x")

        ttk.Label(top, text="CajaFácil", font=("TkDefaultFont", 13, "bold")).pack(
            side="left"
        )
        ttk.Button(
            top, text="Respaldar Base de Datos", command=self._hacer_respaldo
        ).pack(side="right")
        ttk.Button(
            top, text="Restaurar Respaldo", command=self._restaurar_respaldo
        ).pack(side="right", padx=(0, 6))

    def _hacer_respaldo(self):
        try:
            ruta_backup = respaldar_bd()
            messagebox.showinfo(
                "Respaldo exitoso", f"Copia de seguridad guardada en:\n{ruta_backup}"
            )
        except Exception as e:
            messagebox.showerror("Error al respaldar", str(e))

    def _restaurar_respaldo(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar copia de seguridad",
            initialdir="respaldos",
            filetypes=[("Base de datos SQLite", "*.db")],
        )
        if not ruta:
            return

        if not messagebox.askyesno(
            "Confirmar restauración",
            "Esto reemplazará los datos actuales con la copia seleccionada (se guardará un respaldo automático previo). ¿Continuar?",
        ):
            return

        try:
            restaurar_bd(ruta)
            # Refresca la pestaña que esté abierta actualmente
            self._al_cambiar_pestana(None)
            messagebox.showinfo(
                "Restauración completa",
                "La base de datos fue restaurada correctamente.",
            )
        except Exception as e:
            messagebox.showerror("Error al restaurar", str(e))

    def _construir_pestanas(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_inventario = PantallaInventario(self.notebook)
        self.tab_ventas = PantallaVentas(self.notebook)
        self.tab_fiado = PantallaFiado(self.notebook)
        self.tab_gastos = PantallaGastos(self.notebook)
        self.tab_resumen = PantallaResumen(self.notebook)

        self.notebook.add(self.tab_inventario, text="  Inventario  ")
        self.notebook.add(self.tab_ventas, text="  Ventas  ")
        self.notebook.add(self.tab_fiado, text="  Fiado  ")
        self.notebook.add(self.tab_gastos, text="  Gastos  ")
        self.notebook.add(self.tab_resumen, text="  Resumen  ")

        self.notebook.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    def _al_cambiar_pestana(self, event):
        pestana_actual = self.notebook.select()
        if pestana_actual == str(self.tab_inventario):
            self.tab_inventario.cargar_productos()
        elif pestana_actual == str(self.tab_ventas):
            self.tab_ventas.recargar_catalogos()
        elif pestana_actual == str(self.tab_fiado):
            self.tab_fiado.cargar_datos()
        elif pestana_actual == str(self.tab_gastos):
            self.tab_gastos.cargar_gastos()
        elif pestana_actual == str(self.tab_resumen):
            self.tab_resumen.cargar_resumen()
