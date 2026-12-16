import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from tkcalendar import DateEntry
from src.ui.helpers import pesos_a_centavos, centavos_a_pesos
from src.gastos import CATEGORIAS_GASTO, registrar_gasto, listar_gastos

class PantallaGastos(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self._construir_ui()
        self._rango_mes()

    def _construir_ui(self):
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 10))

        ttk.Button(barra, text="+ Registrar Gasto", command=self._abrir_modal_gasto).pack(side="left", padx=(0, 12))

        ttk.Label(barra, text="Desde:").pack(side="left", padx=(5, 2))
        self.cal_desde = DateEntry(barra, width=11, date_pattern="yyyy-mm-dd", state="readonly")
        self.cal_desde.pack(side="left", padx=2)

        ttk.Label(barra, text="Hasta (excl.):").pack(side="left", padx=(8, 2))
        self.cal_hasta = DateEntry(barra, width=11, date_pattern="yyyy-mm-dd", state="readonly")
        self.cal_hasta.pack(side="left", padx=2)

        ttk.Button(barra, text="Filtrar", command=self.cargar_gastos).pack(side="left", padx=6)
        ttk.Button(barra, text="Hoy", width=6, command=self._rango_hoy).pack(side="left", padx=2)
        ttk.Button(barra, text="Este Mes", width=9, command=self._rango_mes).pack(side="left", padx=2)

        columnas = ("id", "fecha", "categoria", "descripcion", "monto")
        self.tabla = ttk.Treeview(self, columns=columnas, show="headings", selectmode="browse")

        encabezados = {
            "id": ("ID", 50, "center"),
            "fecha": ("Fecha", 150, "center"),
            "categoria": ("Categoría", 130, "w"),
            "descripcion": ("Descripción", 280, "w"),
            "monto": ("Monto", 120, "e"),
        }
        for col, (texto, ancho, alineacion) in encabezados.items():
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor=alineacion)

        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)

        frame_pie = ttk.Frame(self)
        frame_pie.pack(side="bottom", fill="x", pady=(8, 0))
        self.lbl_estado = ttk.Label(frame_pie, text="Listo.", foreground="#555555")
        self.lbl_estado.pack(side="left")

        self.lbl_total = ttk.Label(frame_pie, text="Total del período: RD$ 0.00", font=("TkDefaultFont", 10, "bold"))
        self.lbl_total.pack(side="right")

        self.tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _rango_hoy(self):
        hoy = datetime.now().date()
        self.cal_desde.set_date(hoy)
        self.cal_hasta.set_date(hoy + timedelta(days=1))
        self.cargar_gastos()

    def _rango_mes(self):
        hoy = datetime.now().date()
        self.cal_desde.set_date(hoy.replace(day=1))
        self.cal_hasta.set_date(hoy + timedelta(days=1))
        self.cargar_gastos()

    def cargar_gastos(self):
        desde = self.cal_desde.get_date().strftime("%Y-%m-%d")
        hasta = self.cal_hasta.get_date().strftime("%Y-%m-%d")

        if desde >= hasta:
            messagebox.showwarning("Rango inválido", "'Desde' debe ser anterior a 'Hasta'. Se restablecerá el mes actual.")
            self._rango_mes()
            return

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        try:
            filas = listar_gastos(desde=desde, hasta=hasta)
            total_centavos = 0

            for gid, fecha, categoria, descripcion, monto in filas:
                total_centavos += int(monto)
                self.tabla.insert(
                    "", "end",
                    values=(gid, fecha, categoria.capitalize(), descripcion or "-", centavos_a_pesos(int(monto))),
                )

            self.lbl_estado.config(text=f"Mostrando {len(filas)} gastos.")
            self.lbl_total.config(text=f"Total del período: {centavos_a_pesos(total_centavos)}")
        except Exception as e:
            messagebox.showerror("Error al cargar gastos", str(e))

    def _abrir_modal_gasto(self):
        modal = tk.Toplevel(self)
        modal.title("Registrar Gasto")
        modal.geometry("360x250")
        modal.resizable(False, False)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        frame = ttk.Frame(modal, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Categoría:").grid(row=0, column=0, sticky="w", pady=5)
        combo_cat = ttk.Combobox(frame, values=list(CATEGORIAS_GASTO), state="readonly", width=24)
        combo_cat.current(0)
        combo_cat.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Monto ($):").grid(row=1, column=0, sticky="w", pady=5)
        entry_monto = ttk.Entry(frame, width=27)
        entry_monto.grid(row=1, column=1, pady=5)
        entry_monto.focus()

        ttk.Label(frame, text="Descripción:").grid(row=2, column=0, sticky="w", pady=5)
        entry_desc = ttk.Entry(frame, width=27)
        entry_desc.grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Fecha:").grid(row=3, column=0, sticky="w", pady=5)
        cal_fecha = DateEntry(frame, width=24, date_pattern="yyyy-mm-dd", state="readonly")
        cal_fecha.grid(row=3, column=1, pady=5)

        def guardar():
            try:
                categoria = combo_cat.get().strip()
                monto_centavos = pesos_a_centavos(entry_monto.get())
                descripcion = entry_desc.get().strip() or None
                fecha_str = cal_fecha.get_date().strftime("%Y-%m-%d")

                gasto_id = registrar_gasto(categoria=categoria, monto=monto_centavos, descripcion=descripcion, fecha=fecha_str)
                modal.destroy()
                self.cargar_gastos()
                messagebox.showinfo("Gasto registrado", f"Gasto #{gasto_id} guardado correctamente.")
            except ValueError as e:
                messagebox.showerror("Error de validación", str(e), parent=modal)

        ttk.Button(frame, text="Guardar Gasto", command=guardar).grid(row=4, column=0, columnspan=2, pady=15)