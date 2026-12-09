import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from src.ui.helpers import pesos_a_centavos, centavos_a_pesos
from src.gastos import CATEGORIAS_GASTO, registrar_gasto, listar_gastos


class PantallaGastos(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self._construir_ui()
        self.cargar_gastos()

    def _construir_ui(self):
        # --- Barra superior: Acciones y Filtro de Fechas ---
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 10))

        ttk.Button(
            barra, text="+ Registrar Gasto", command=self._abrir_modal_gasto
        ).pack(side="left", padx=(0, 15))

        hoy = datetime.now()
        primer_dia_mes = hoy.replace(day=1).strftime("%Y-%m-%d")
        manana = (hoy + timedelta(days=1)).strftime("%Y-%m-%d")

        ttk.Label(barra, text="Desde:").pack(side="left", padx=(5, 2))
        self.entry_desde = ttk.Entry(barra, width=12)
        self.entry_desde.insert(0, primer_dia_mes)
        self.entry_desde.pack(side="left", padx=2)

        ttk.Label(barra, text="Hasta (excl.):").pack(side="left", padx=(10, 2))
        self.entry_hasta = ttk.Entry(barra, width=12)
        self.entry_hasta.insert(0, manana)
        self.entry_hasta.pack(side="left", padx=2)

        ttk.Button(barra, text="Filtrar", command=self.cargar_gastos).pack(
            side="left", padx=8
        )

        # --- Tabla Treeview ---
        columnas = ("id", "fecha", "categoria", "descripcion", "monto")
        self.tabla = ttk.Treeview(
            self, columns=columnas, show="headings", selectmode="browse"
        )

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

        # --- Pie con total del período ---
        frame_pie = ttk.Frame(self)
        frame_pie.pack(side="bottom", fill="x", pady=(8, 0))
        self.lbl_estado = ttk.Label(frame_pie, text="Listo.", foreground="#555555")
        self.lbl_estado.pack(side="left")

        self.lbl_total = ttk.Label(
            frame_pie,
            text="Total del período: $ 0.00",
            font=("TkDefaultFont", 10, "bold"),
        )
        self.lbl_total.pack(side="right")

        self.tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def cargar_gastos(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        desde = self.entry_desde.get().strip()
        hasta = self.entry_hasta.get().strip()

        try:
            filas = listar_gastos(desde=desde, hasta=hasta)
            total_centavos = 0

            for gid, fecha, categoria, descripcion, monto in filas:
                total_centavos += int(monto)
                self.tabla.insert(
                    "",
                    "end",
                    values=(
                        gid,
                        fecha,
                        categoria.capitalize(),
                        descripcion or "-",
                        centavos_a_pesos(int(monto)),
                    ),
                )

            self.lbl_estado.config(text=f"Mostrando {len(filas)} gastos.")
            self.lbl_total.config(
                text=f"Total del período: {centavos_a_pesos(total_centavos)}"
            )

        except ValueError as e:
            messagebox.showerror("Rango inválido", str(e))
        except Exception as e:
            messagebox.showerror("Error al cargar gastos", str(e))

    def _abrir_modal_gasto(self):
        modal = tk.Toplevel(self)
        modal.title("Registrar Gasto")
        modal.geometry("360x260")
        modal.resizable(False, False)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        frame = ttk.Frame(modal, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Categoría:").grid(row=0, column=0, sticky="w", pady=5)
        combo_cat = ttk.Combobox(
            frame, values=list(CATEGORIAS_GASTO), state="readonly", width=24
        )
        combo_cat.current(0)
        combo_cat.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Monto ($):").grid(row=1, column=0, sticky="w", pady=5)
        entry_monto = ttk.Entry(frame, width=27)
        entry_monto.grid(row=1, column=1, pady=5)
        entry_monto.focus()

        ttk.Label(frame, text="Descripción:").grid(row=2, column=0, sticky="w", pady=5)
        entry_desc = ttk.Entry(frame, width=27)
        entry_desc.grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Fecha (AAAA-MM-DD):").grid(
            row=3, column=0, sticky="w", pady=5
        )
        entry_fecha = ttk.Entry(frame, width=27)
        entry_fecha.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        entry_fecha.grid(row=3, column=1, pady=5)

        def guardar():
            try:
                categoria = combo_cat.get().strip()
                monto_centavos = pesos_a_centavos(entry_monto.get())
                descripcion = entry_desc.get().strip() or None
                fecha = entry_fecha.get().strip() or None

                gasto_id = registrar_gasto(
                    categoria=categoria,
                    monto=monto_centavos,
                    descripcion=descripcion,
                    fecha=fecha,
                )
                modal.destroy()
                self.cargar_gastos()
                messagebox.showinfo(
                    "Gasto registrado", f"Gasto #{gasto_id} guardado correctamente."
                )
            except ValueError as e:
                messagebox.showerror("Error de validación", str(e), parent=modal)
            except Exception as e:
                messagebox.showerror("Error inesperado", str(e), parent=modal)

        ttk.Button(frame, text="Guardar Gasto", command=guardar).grid(
            row=4, column=0, columnspan=2, pady=15
        )
