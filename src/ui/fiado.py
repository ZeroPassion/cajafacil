import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from src.ui.helpers import pesos_a_centavos, centavos_a_pesos
from src.clientes import listar_clientes, crear_cliente, eliminar_cliente_inteligente
from src.fiado import (
    clientes_con_deuda,
    saldo_cliente,
    registrar_abono,
    estado_cuenta_cliente,
)
from src.ui.recibo_pdf import generar_recibo_pdf


class PantallaFiado(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.clientes_cache = {}  # id -> {"nombre": str, "telefono": str, "saldo": int}
        self._construir_ui()
        self.cargar_datos()

    def _construir_ui(self):
        # --- Barra superior de botones ---
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 10))

        ttk.Button(
            barra, text="+ Nuevo Cliente", command=self._abrir_modal_cliente
        ).pack(side="left", padx=(0, 5))
        ttk.Button(barra, text="Registrar Abono", command=self._abrir_modal_abono).pack(
            side="left", padx=5
        )
        ttk.Button(
            barra, text="Imprimir Recibo PDF", command=self._generar_recibo_seleccionado
        ).pack(side="left", padx=5)
        ttk.Button(
            barra, text="Eliminar / Desactivar", command=self._eliminar_cliente
        ).pack(side="left", padx=5)

        ttk.Separator(barra, orient="vertical").pack(side="left", fill="y", padx=10)

        self.var_solo_deudores = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            barra,
            text="Mostrar solo clientes con deuda",
            variable=self.var_solo_deudores,
            command=self.cargar_datos,
        ).pack(side="left", padx=5)

        ttk.Button(barra, text="Actualizar", command=self.cargar_datos).pack(
            side="right"
        )

        # --- Tabla Treeview ---
        columnas = ("id", "nombre", "telefono", "saldo")
        self.tabla = ttk.Treeview(
            self, columns=columnas, show="headings", selectmode="browse"
        )
        self.tabla.bind("<Delete>", lambda e: self._eliminar_cliente())

        encabezados = {
            "id": ("ID", 50, "center"),
            "nombre": ("Cliente", 240, "w"),
            "telefono": ("Teléfono", 150, "center"),
            "saldo": ("Deuda Pendiente", 140, "e"),
        }
        for col, (texto, ancho, alineacion) in encabezados.items():
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor=alineacion)

        self.tabla.tag_configure("con_deuda", background="#fff3cd")
        self.tabla.tag_configure("sin_deuda", background="#ffffff")

        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)

        # --- Barra inferior con total por cobrar ---
        frame_pie = ttk.Frame(self)
        frame_pie.pack(side="bottom", fill="x", pady=(8, 0))
        self.lbl_estado = ttk.Label(frame_pie, text="Listo.", foreground="#555555")
        self.lbl_estado.pack(side="left")

        self.lbl_total_cartera = ttk.Label(
            frame_pie,
            text="Total por cobrar: $ 0.00",
            font=("TkDefaultFont", 10, "bold"),
        )
        self.lbl_total_cartera.pack(side="right")

        self.tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def cargar_datos(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        self.clientes_cache.clear()

        try:
            # Mapa de teléfonos desde listar_clientes()
            telefonos = {c[0]: (c[2] or "-") for c in listar_clientes()}
            total_cartera = 0

            if self.var_solo_deudores.get():
                filas = clientes_con_deuda()  # (id, nombre, saldo)
                registros = [
                    (cid, nombre, telefonos.get(cid, "-"), int(saldo))
                    for cid, nombre, saldo in filas
                ]
            else:
                registros = []
                for cid, nombre, tel, _ in listar_clientes():
                    deuda = int(saldo_cliente(cid))
                    registros.append((cid, nombre, tel or "-", deuda))

            for cid, nombre, tel, saldo in registros:
                self.clientes_cache[cid] = {
                    "id": cid,
                    "nombre": nombre,
                    "telefono": tel,
                    "saldo": saldo,
                }
                total_cartera += saldo
                tag = ("con_deuda",) if saldo > 0 else ("sin_deuda",)
                self.tabla.insert(
                    "",
                    "end",
                    values=(cid, nombre, tel, centavos_a_pesos(saldo)),
                    tags=tag,
                )

            self.lbl_estado.config(text=f"Mostrando {len(registros)} clientes.")
            self.lbl_total_cartera.config(
                text=f"Total por cobrar: {centavos_a_pesos(total_cartera)}"
            )

        except Exception as e:
            messagebox.showerror("Error al cargar fiados", str(e))

    def _obtener_cliente_seleccionado(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Atención", "Selecciona un cliente de la tabla primero."
            )
            return None
        valores = self.tabla.item(seleccion[0])["values"]
        cid = int(valores[0])
        return self.clientes_cache.get(cid)

    def _abrir_modal_cliente(self):
        modal = tk.Toplevel(self)
        modal.title("Nuevo Cliente")
        modal.geometry("340x200")
        modal.resizable(False, False)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        frame = ttk.Frame(modal, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Nombre:").grid(row=0, column=0, sticky="w", pady=5)
        entry_nombre = ttk.Entry(frame, width=26)
        entry_nombre.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Teléfono (opcional):").grid(
            row=1, column=0, sticky="w", pady=5
        )
        entry_tel = ttk.Entry(frame, width=26)
        entry_tel.grid(row=1, column=1, pady=5)

        def guardar():
            try:
                nombre = entry_nombre.get().strip()
                telefono = entry_tel.get().strip() or None
                if not nombre:
                    raise ValueError("El nombre del cliente no puede estar vacío.")

                res = crear_cliente(nombre=nombre, telefono=telefono)
                if res is None:
                    raise ValueError(
                        "No se pudo crear el cliente. Verifica que el teléfono no esté repetido."
                    )

                modal.destroy()
                self.cargar_datos()
                messagebox.showinfo(
                    "Cliente creado", f"Cliente '{nombre}' registrado correctamente."
                )
            except ValueError as e:
                messagebox.showerror("Dato inválido", str(e), parent=modal)
            except Exception as e:
                messagebox.showerror("Error inesperado", str(e), parent=modal)

        ttk.Button(frame, text="Guardar", command=guardar).grid(
            row=2, column=0, columnspan=2, pady=15
        )

    def _abrir_modal_abono(self):
        cliente = self._obtener_cliente_seleccionado()
        if not cliente:
            return

        if cliente["saldo"] <= 0:
            messagebox.showinfo(
                "Sin deuda",
                f"El cliente '{cliente['nombre']}' no tiene saldo pendiente.",
            )
            return

        modal = tk.Toplevel(self)
        modal.title("Registrar Abono")
        modal.geometry("350x230")
        modal.resizable(False, False)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        frame = ttk.Frame(modal, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text=f"Cliente: {cliente['nombre']}",
            font=("TkDefaultFont", 9, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))
        ttk.Label(
            frame,
            text=f"Deuda actual: {centavos_a_pesos(cliente['saldo'])}",
            foreground="#b02a37",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))

        ttk.Label(frame, text="Monto a abonar ($):").grid(
            row=2, column=0, sticky="w", pady=5
        )
        entry_monto = ttk.Entry(frame, width=22)
        entry_monto.grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Nota (opcional):").grid(
            row=3, column=0, sticky="w", pady=5
        )
        entry_nota = ttk.Entry(frame, width=22)
        entry_nota.grid(row=3, column=1, pady=5)

        def confirmar():
            try:
                monto_centavos = pesos_a_centavos(entry_monto.get())
                nota = entry_nota.get().strip() or None

                abono_id = registrar_abono(
                    cliente_id=cliente["id"], monto=monto_centavos, nota=nota
                )
                modal.destroy()
                self.cargar_datos()
                messagebox.showinfo(
                    "Abono registrado", f"Abono #{abono_id} aplicado correctamente."
                )
            except ValueError as e:
                messagebox.showerror("Error de validación", str(e), parent=modal)
            except Exception as e:
                messagebox.showerror("Error inesperado", str(e), parent=modal)

        ttk.Button(frame, text="Confirmar Abono", command=confirmar).grid(
            row=4, column=0, columnspan=2, pady=15
        )

    def _generar_recibo_seleccionado(self):
        cliente = self._obtener_cliente_seleccionado()
        if not cliente:
            return

        nombre_sugerido = f"Estado_Cuenta_{cliente['nombre'].replace(' ', '_')}.pdf"
        ruta_pdf = filedialog.asksaveasfilename(
            title="Guardar Comprobante PDF",
            defaultextension=".pdf",
            initialfile=nombre_sugerido,
            filetypes=[("Archivo PDF", "*.pdf")],
        )
        if not ruta_pdf:
            return

        try:
            datos = estado_cuenta_cliente(cliente["id"])
            generar_recibo_pdf(datos, ruta_pdf)
            messagebox.showinfo(
                "Recibo generado", f"Comprobante guardado en:\n{ruta_pdf}"
            )
            if os.name == "nt":
                os.startfile(ruta_pdf)
        except Exception as e:
            messagebox.showerror("Error al generar PDF", str(e))

    def _eliminar_cliente(self):
        cliente = self._obtener_cliente_seleccionado()
        if not cliente:
            return

        if cliente["saldo"] > 0:
            messagebox.showwarning(
                "Deuda pendiente",
                f"No puedes eliminar ni desactivar a '{cliente['nombre']}' porque debe {centavos_a_pesos(cliente['saldo'])}.",
            )
            return

        if not messagebox.askyesno(
            "Confirmar", f"¿Eliminar o desactivar a '{cliente['nombre']}'?"
        ):
            return

        try:
            accion = eliminar_cliente_inteligente(cliente["id"])
            self.cargar_datos()
            if accion == "eliminado":
                messagebox.showinfo(
                    "Eliminado",
                    f"Cliente '{cliente['nombre']}' eliminado definitivamente (no tenía historial).",
                )
            else:
                messagebox.showinfo(
                    "Desactivado",
                    f"Cliente '{cliente['nombre']}' desactivado para conservar su historial contable.",
                )
        except Exception as e:
            messagebox.showerror("Error", str(e))
