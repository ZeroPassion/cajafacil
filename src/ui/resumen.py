import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from decimal import Decimal
from tkcalendar import DateEntry

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from src.ui.helpers import centavos_a_pesos
from src.resumen import resumen_periodo
from src.gastos import gastos_por_categoria

class PantallaResumen(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.labels_metricas = {}
        self.datos_actuales = None
        self.categorias_actuales = []
        self._construir_ui()
        self._rango_mes()

    def _construir_ui(self):
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 12))

        ttk.Label(barra, text="Desde:").pack(side="left", padx=(0, 4))
        self.cal_desde = DateEntry(barra, width=11, date_pattern="yyyy-mm-dd", state="readonly")
        self.cal_desde.pack(side="left", padx=4)

        ttk.Label(barra, text="Hasta (excl.):").pack(side="left", padx=(10, 4))
        self.cal_hasta = DateEntry(barra, width=11, date_pattern="yyyy-mm-dd", state="readonly")
        self.cal_hasta.pack(side="left", padx=4)

        ttk.Button(barra, text="Calcular", command=self.cargar_resumen).pack(side="left", padx=8)
        ttk.Button(barra, text="Hoy", width=6, command=self._rango_hoy).pack(side="left", padx=2)
        ttk.Button(barra, text="7 Días", width=7, command=self._rango_semana).pack(side="left", padx=2)
        ttk.Button(barra, text="Este Mes", width=9, command=self._rango_mes).pack(side="left", padx=2)

        self.lbl_alerta_stock = ttk.Label(barra, text="", foreground="#b02a37", font=("TkDefaultFont", 9, "bold"))
        self.lbl_alerta_stock.pack(side="right")

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True)

        # Izquierda: Tarjetas de indicadores
        panel_metricas = ttk.LabelFrame(cuerpo, text="Indicadores del Período", padding=12)
        panel_metricas.pack(side="left", fill="both", expand=True, padx=(0, 8))

        indicadores = [
            ("ventas", "Ventas Totales:", "#1f2937"),
            ("costo_ventas", "Costo de Ventas:", "#4b5563"),
            ("ganancia_bruta", "Ganancia Bruta:", "#0f766e"),
            ("gastos", "Gastos Operativos:", "#b45309"),
            ("ganancia_estimada", "Ganancia Estimada:", "#15803d"),
            ("cobrado", "Dinero Cobrado:", "#1d4ed8"),
            ("por_cobrar", "Por Cobrar (Fiado total):", "#b91c1c"),
            ("mercancia_comprada", "Compra de Mercancía:", "#6b7280"),
        ]

        for fila, (clave, titulo, color) in enumerate(indicadores):
            ttk.Label(panel_metricas, text=titulo, font=("TkDefaultFont", 10)).grid(
                row=fila, column=0, sticky="w", pady=6, padx=(0, 15)
            )
            lbl_val = ttk.Label(panel_metricas, text="$ 0.00", font=("TkDefaultFont", 11, "bold"), foreground=color)
            lbl_val.grid(row=fila, column=1, sticky="e", pady=6)
            self.labels_metricas[clave] = lbl_val

        panel_metricas.columnconfigure(1, weight=1)

        # Derecha: Gráfico con selector de vista
        panel_grafico = ttk.LabelFrame(cuerpo, text="Análisis Visual", padding=10)
        panel_grafico.pack(side="right", fill="both", expand=True, padx=(8, 0))

        top_graf = ttk.Frame(panel_grafico)
        top_graf.pack(fill="x", pady=(0, 6))
        ttk.Label(top_graf, text="Vista:").pack(side="left", padx=(0, 5))
        self.combo_grafico = ttk.Combobox(
            top_graf,
            values=["Gastos por Categoría", "Balance del Período"],
            state="readonly",
            width=24,
        )
        self.combo_grafico.current(0)
        self.combo_grafico.pack(side="left")
        self.combo_grafico.bind("<<ComboboxSelected>>", lambda e: self._dibujar_grafico())

        self.figura = Figure(figsize=(4.5, 3.4), dpi=100)
        self.ax = self.figura.add_subplot(111)
        self.canvas_mpl = FigureCanvasTkAgg(self.figura, master=panel_grafico)
        self.canvas_mpl.get_tk_widget().pack(fill="both", expand=True)

    def _rango_hoy(self):
        hoy = datetime.now().date()
        self.cal_desde.set_date(hoy)
        self.cal_hasta.set_date(hoy + timedelta(days=1))
        self.cargar_resumen()

    def _rango_semana(self):
        hoy = datetime.now().date()
        self.cal_desde.set_date(hoy - timedelta(days=7))
        self.cal_hasta.set_date(hoy + timedelta(days=1))
        self.cargar_resumen()

    def _rango_mes(self):
        hoy = datetime.now().date()
        self.cal_desde.set_date(hoy.replace(day=1))
        self.cal_hasta.set_date(hoy + timedelta(days=1))
        self.cargar_resumen()

    def cargar_resumen(self):
        desde = self.cal_desde.get_date().strftime("%Y-%m-%d")
        hasta = self.cal_hasta.get_date().strftime("%Y-%m-%d")

        if desde >= hasta:
            messagebox.showwarning("Rango inválido", "'Desde' debe ser anterior a 'Hasta'. Se restablecerá el mes actual.")
            self._rango_mes()
            return

        try:
            self.datos_actuales = resumen_periodo(desde=desde, hasta=hasta)
            self.categorias_actuales = gastos_por_categoria(desde=desde, hasta=hasta)

            for clave, lbl in self.labels_metricas.items():
                lbl.config(text=centavos_a_pesos(int(self.datos_actuales.get(clave, 0))))

            ganancia = int(self.datos_actuales["ganancia_estimada"])
            self.labels_metricas["ganancia_estimada"].config(
                foreground="#15803d" if ganancia >= 0 else "#b91c1c"
            )

            bajo_stock = int(self.datos_actuales["productos_bajo_stock"])
            if bajo_stock > 0:
                self.lbl_alerta_stock.config(text=f"⚠ {bajo_stock} producto(s) bajo stock mínimo", foreground="#b02a37")
            else:
                self.lbl_alerta_stock.config(text="✓ Stock óptimo", foreground="#15803d")

            self._dibujar_grafico()
        except Exception as e:
            messagebox.showerror("Error al calcular resumen", str(e))

    def _dibujar_grafico(self):
        if not self.datos_actuales:
            return
        self.ax.clear()
        vista = self.combo_grafico.get()

        if vista == "Gastos por Categoría":
            if not self.categorias_actuales:
                self.ax.text(0.5, 0.5, "Sin gastos registrados\nen este período", ha="center", va="center", fontsize=10)
                self.ax.set_xticks([])
                self.ax.set_yticks([])
            else:
                cats = [c[0].capitalize() for c in self.categorias_actuales]
                montos = [float(Decimal(c[1]) / Decimal("100")) for c in self.categorias_actuales]
                self.ax.barh(cats[::-1], montos[::-1], color="#d97706", height=0.55)
                self.ax.set_xlabel("Pesos ($)", fontsize=9)
                self.ax.set_title("Distribución de Gastos por Categoría", fontsize=10, fontweight="bold")
                self.ax.grid(axis="x", linestyle="--", alpha=0.4)
        else:
            etiquetas = ["Ventas", "Costo\nVentas", "Gastos\nOper.", "Ganancia\nEst."]
            valores = [
                float(Decimal(self.datos_actuales["ventas"]) / Decimal("100")),
                float(Decimal(self.datos_actuales["costo_ventas"]) / Decimal("100")),
                float(Decimal(self.datos_actuales["gastos"]) / Decimal("100")),
                float(Decimal(self.datos_actuales["ganancia_estimada"]) / Decimal("100")),
            ]
            colores = ["#2563eb", "#64748b", "#d97706", "#16a34a" if valores[3] >= 0 else "#dc2626"]
            self.ax.bar(etiquetas, valores, color=colores, width=0.5)
            self.ax.axhline(0, color="#374151", linewidth=0.8)
            self.ax.set_ylabel("Pesos ($)", fontsize=9)
            self.ax.set_title("Balance Financiero del Período", fontsize=10, fontweight="bold")
            self.ax.grid(axis="y", linestyle="--", alpha=0.4)

        self.figura.tight_layout()
        self.canvas_mpl.draw()
