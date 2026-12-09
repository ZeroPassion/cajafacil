import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from decimal import Decimal

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from src.ui.helpers import centavos_a_pesos
from src.resumen import resumen_periodo


class PantallaResumen(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.labels_metricas = {}
        self.datos_actuales = None
        self._construir_ui()
        self.cargar_resumen()

    def _construir_ui(self):
        # --- Barra superior de rango de fechas ---
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 12))

        hoy = datetime.now()
        primer_dia_mes = hoy.replace(day=1).strftime("%Y-%m-%d")
        manana = (hoy + timedelta(days=1)).strftime("%Y-%m-%d")

        ttk.Label(barra, text="Desde:").pack(side="left", padx=(0, 4))
        self.entry_desde = ttk.Entry(barra, width=12)
        self.entry_desde.insert(0, primer_dia_mes)
        self.entry_desde.pack(side="left", padx=4)

        ttk.Label(barra, text="Hasta (excl.):").pack(side="left", padx=(12, 4))
        self.entry_hasta = ttk.Entry(barra, width=12)
        self.entry_hasta.insert(0, manana)
        self.entry_hasta.pack(side="left", padx=4)

        ttk.Button(barra, text="Calcular Resumen", command=self.cargar_resumen).pack(
            side="left", padx=12
        )

        self.lbl_alerta_stock = ttk.Label(
            barra, text="", foreground="#b02a37", font=("TkDefaultFont", 9, "bold")
        )
        self.lbl_alerta_stock.pack(side="right")

        # --- Contenedor principal dividido en 2 columnas ---
        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True)

        # Columna Izquierda: Tarjetas de indicadores
        panel_metricas = ttk.LabelFrame(
            cuerpo, text="Indicadores del Período", padding=12
        )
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
            lbl_val = ttk.Label(
                panel_metricas,
                text="$ 0.00",
                font=("TkDefaultFont", 11, "bold"),
                foreground=color,
            )
            lbl_val.grid(row=fila, column=1, sticky="e", pady=6)
            self.labels_metricas[clave] = lbl_val

        panel_metricas.columnconfigure(1, weight=1)

        # Columna Derecha: Gráfico con Matplotlib
        panel_grafico = ttk.LabelFrame(
            cuerpo, text="Balance Visual del Período", padding=10
        )
        panel_grafico.pack(side="right", fill="both", expand=True, padx=(8, 0))

        self.figura = Figure(figsize=(4.5, 3.6), dpi=100)
        self.ax = self.figura.add_subplot(111)

        self.canvas_mpl = FigureCanvasTkAgg(self.figura, master=panel_grafico)
        self.canvas_mpl.get_tk_widget().pack(fill="both", expand=True)

    def cargar_resumen(self):
        desde = self.entry_desde.get().strip()
        hasta = self.entry_hasta.get().strip()

        try:
            datos = resumen_periodo(desde=desde, hasta=hasta)
            self.datos_actuales = datos

            for clave, lbl in self.labels_metricas.items():
                monto_centavos = int(datos.get(clave, 0))
                lbl.config(text=centavos_a_pesos(monto_centavos))

            # Color dinámico para la ganancia estimada (verde si es positiva, rojo si hay pérdida)
            ganancia = int(datos["ganancia_estimada"])
            color_ganancia = "#15803d" if ganancia >= 0 else "#b91c1c"
            self.labels_metricas["ganancia_estimada"].config(foreground=color_ganancia)

            # Alerta de productos bajo stock
            bajo_stock = int(datos["productos_bajo_stock"])
            if bajo_stock > 0:
                self.lbl_alerta_stock.config(
                    text=f"⚠ {bajo_stock} producto(s) bajo stock mínimo"
                )
            else:
                self.lbl_alerta_stock.config(
                    text="✓ Stock en niveles normales", foreground="#15803d"
                )

            self._actualizar_grafico(datos)

        except ValueError as e:
            messagebox.showerror("Rango inválido", str(e))
        except Exception as e:
            messagebox.showerror("Error al calcular resumen", str(e))

    def _actualizar_grafico(self, datos: dict):
        self.ax.clear()

        etiquetas = ["Ventas", "Costo\nVentas", "Gastos\nOper.", "Ganancia\nEst."]
        # Convertimos centavos (int) a pesos usando Decimal antes de graficar
        valores = [
            float(Decimal(datos["ventas"]) / Decimal("100")),
            float(Decimal(datos["costo_ventas"]) / Decimal("100")),
            float(Decimal(datos["gastos"]) / Decimal("100")),
            float(Decimal(datos["ganancia_estimada"]) / Decimal("100")),
        ]
        colores = [
            "#2563eb",
            "#64748b",
            "#d97706",
            "#16a34a" if valores[3] >= 0 else "#dc2626",
        ]

        barras = self.ax.bar(etiquetas, valores, color=colores, width=0.55)
        self.ax.axhline(0, color="#374151", linewidth=0.8)
        self.ax.set_ylabel("Pesos ($)", fontsize=9)
        self.ax.set_title(
            "Resumen Financiero del Período", fontsize=10, fontweight="bold"
        )
        self.ax.tick_params(axis="both", labelsize=8.5)
        self.ax.grid(axis="y", linestyle="--", alpha=0.4)

        # Etiquetas con el monto encima de cada barra
        for barra, val in zip(barras, valores):
            altura = barra.get_height()
            offset = 4 if altura >= 0 else -12
            self.ax.annotate(
                f"${val:,.0f}",
                xy=(barra.get_x() + barra.get_width() / 2, altura),
                xytext=(0, offset),
                textcoords="offset points",
                ha="center",
                va="bottom" if altura >= 0 else "top",
                fontsize=8,
                fontweight="bold",
            )

        self.figura.tight_layout()
        self.canvas_mpl.draw()
