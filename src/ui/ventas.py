import os
import tkinter as tk
from tkinter import ttk, messagebox
from src.ui.helpers import centavos_a_pesos
from src.inventario import listar_productos
from src.clientes import listar_clientes, crear_cliente
from src.ventas import LineaVenta, registrar_venta
from src.fiado import estado_cuenta_cliente
from src.ui.recibo_pdf import generar_recibo_pdf


class PantallaVentas(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.productos_map = {}  # "ID - Nombre" -> dict producto
        self.clientes_map = {}  # "ID - Nombre" -> id_cliente
        self.carrito = (
            {}
        )  # producto_id -> {"nombre": str, "precio": int, "stock": int, "cantidad": int}

        self._construir_ui()
        self.recargar_catalogos()

    def _construir_ui(self):
        # --- Sección 1: Agregar producto al carrito ---
        ttk.Label(frame_agregar, text="Buscar:").pack(side="left", padx=(0, 4))
        self.var_buscar_prod = tk.StringVar()
        entry_buscar = ttk.Entry(
            frame_agregar, textvariable=self.var_buscar_prod, width=16
        )
        entry_buscar.pack(side="left", padx=(0, 8))
        entry_buscar.bind("<KeyRelease>", lambda e: self._filtrar_productos_combo())

        frame_agregar = ttk.LabelFrame(self, text="Agregar Producto", padding=10)
        frame_agregar.pack(fill="x", pady=(0, 10))

        ttk.Label(frame_agregar, text="Producto:").pack(side="left", padx=(0, 5))
        self.combo_producto = ttk.Combobox(frame_agregar, state="readonly", width=35)
        self.combo_producto.pack(side="left", padx=5)

        ttk.Label(frame_agregar, text="Cantidad:").pack(side="left", padx=(10, 5))
        self.entry_cantidad = ttk.Entry(frame_agregar, width=8)
        self.entry_cantidad.insert(0, "1")
        self.entry_cantidad.pack(side="left", padx=5)

        ttk.Button(
            frame_agregar, text="+ Agregar al carrito", command=self._agregar_al_carrito
        ).pack(side="left", padx=10)
        ttk.Button(
            frame_agregar, text="Refrescar listas", command=self.recargar_catalogos
        ).pack(side="right")

        # --- Sección 2: Tabla del carrito ---
        frame_tabla = ttk.Frame(self)
        frame_tabla.pack(fill="both", expand=True)

        columnas = ("id", "producto", "precio", "cantidad", "subtotal")
        self.tabla = ttk.Treeview(
            frame_tabla, columns=columnas, show="headings", selectmode="browse"
        )

        encabezados = {
            "id": ("ID", 50, "center"),
            "producto": ("Producto", 240, "w"),
            "precio": ("Precio Unit.", 110, "e"),
            "cantidad": ("Cantidad", 80, "center"),
            "subtotal": ("Subtotal", 120, "e"),
        }
        for col, (texto, ancho, alineacion) in encabezados.items():
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor=alineacion)

        scroll = ttk.Scrollbar(frame_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # --- Sección 3: Pago y Total ---
        frame_pago = ttk.LabelFrame(self, text="Detalles de Cobro", padding=10)
        frame_pago.pack(fill="x", pady=(10, 0))

        ttk.Button(
            frame_pago, text="Quitar seleccionado", command=self._quitar_del_carrito
        ).pack(side="left", padx=(0, 15))

        ttk.Label(frame_pago, text="Tipo de pago:").pack(side="left", padx=5)
        self.var_pago = tk.StringVar(value="c")
        ttk.Radiobutton(
            frame_pago,
            text="Contado",
            variable=self.var_pago,
            value="c",
            command=self._toggle_cliente,
        ).pack(side="left", padx=5)
        ttk.Radiobutton(
            frame_pago,
            text="Fiado",
            variable=self.var_pago,
            value="f",
            command=self._toggle_cliente,
        ).pack(side="left", padx=5)

        ttk.Label(frame_pago, text="Cliente:").pack(side="left", padx=(15, 5))
        self.combo_cliente = ttk.Combobox(frame_pago, state="disabled", width=25)
        self.combo_cliente.pack(side="left", padx=5)
        self.btn_nuevo_cliente = ttk.Button(
            frame_pago,
            text="+ Nuevo",
            width=8,
            state="disabled",
            command=self._abrir_modal_cliente_rapido,
        )
        self.btn_nuevo_cliente.pack(side="left", padx=(2, 10))

        ttk.Button(
            frame_pago, text="Registrar Venta", command=self._confirmar_venta
        ).pack(side="right", padx=(10, 0))
        self.lbl_total = ttk.Label(
            frame_pago, text="Total: $ 0.00", font=("TkDefaultFont", 12, "bold")
        )
        self.lbl_total.pack(side="right", padx=15)

    def recargar_catalogos(self):
        """Actualiza los Combobox de productos y clientes desde la BD."""
        try:
            self.productos_map.clear()
            opciones_prod = []
            for row in listar_productos():
                prod_id, nombre, _, _, precio, stock, _, _ = row
                etiqueta = f"{prod_id} - {nombre} (Stock: {stock})"
                self.productos_map[etiqueta] = {
                    "id": prod_id,
                    "nombre": nombre,
                    "precio": int(precio),
                    "stock": int(stock),
                }
                opciones_prod.append(etiqueta)
            self.combo_producto["values"] = opciones_prod
            if opciones_prod:
                self.combo_producto.current(0)

            self.clientes_map.clear()
            opciones_cli = []
            for row in listar_clientes():
                cli_id, nombre, _, _ = row
                etiqueta = f"{cli_id} - {nombre}"
                self.clientes_map[etiqueta] = cli_id
                opciones_cli.append(etiqueta)
            self.combo_cliente["values"] = opciones_cli
            if opciones_cli:
                self.combo_cliente.current(0)

        except Exception as e:
            messagebox.showerror("Error al cargar catálogos", str(e))

    def _filtrar_productos_combo(self):
        filtro = self.var_buscar_prod.get().strip().lower()
        coincidencias = [
            etiqueta
            for etiqueta in self.productos_map.keys()
            if filtro in etiqueta.lower()
        ]
        self.combo_producto["values"] = coincidencias
        if coincidencias:
            self.combo_producto.current(0)
        else:
            self.combo_producto.set("")

    def _toggle_cliente(self):
        if self.var_pago.get() == "f":
            self.combo_cliente.configure(state="readonly")
            self.btn_nuevo_cliente.configure(state="normal")
        else:
            self.combo_cliente.configure(state="disabled")
            self.btn_nuevo_cliente.configure(state="disabled")

    def _agregar_al_carrito(self):
        seleccion = self.combo_producto.get()
        if not seleccion or seleccion not in self.productos_map:
            messagebox.showwarning("Atención", "Selecciona un producto válido.")
            return

        try:
            cantidad = int(self.entry_cantidad.get().strip())
            if cantidad <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Dato inválido", "La cantidad debe ser un número entero mayor a 0."
            )
            return

        prod = self.productos_map[seleccion]
        pid = prod["id"]
        cantidad_acumulada = self.carrito.get(pid, {}).get("cantidad", 0) + cantidad

        if cantidad_acumulada > prod["stock"]:
            messagebox.showerror(
                "Stock insuficiente",
                f"Solo hay {prod['stock']} unidades disponibles de '{prod['nombre']}'.",
            )
            return

        self.carrito[pid] = {
            "nombre": prod["nombre"],
            "precio": prod["precio"],
            "stock": prod["stock"],
            "cantidad": cantidad_acumulada,
        }
        self.entry_cantidad.delete(0, tk.END)
        self.entry_cantidad.insert(0, "1")
        self._refrescar_tabla_carrito()

    def _quitar_del_carrito(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Atención", "Selecciona una línea del carrito para quitar."
            )
            return
        valores = self.tabla.item(seleccion[0])["values"]
        pid = int(valores[0])
        self.carrito.pop(pid, None)
        self._refrescar_tabla_carrito()

    def _refrescar_tabla_carrito(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        total_centavos = 0
        for pid, item in self.carrito.items():
            subtotal = item["precio"] * item["cantidad"]
            total_centavos += subtotal
            self.tabla.insert(
                "",
                "end",
                values=(
                    pid,
                    item["nombre"],
                    centavos_a_pesos(item["precio"]),
                    item["cantidad"],
                    centavos_a_pesos(subtotal),
                ),
            )

        self.lbl_total.config(text=f"Total: {centavos_a_pesos(total_centavos)}")

    def _confirmar_venta(self):
        if not self.carrito:
            messagebox.showwarning(
                "Carrito vacío",
                "Agrega al menos un producto antes de registrar la venta.",
            )
            return

        tipo_pago = self.var_pago.get()
        cliente_id = None

        if tipo_pago == "f":
            cli_sel = self.combo_cliente.get()
            if not cli_sel or cli_sel not in self.clientes_map:
                messagebox.showerror(
                    "Cliente requerido",
                    "Selecciona un cliente válido para registrar una venta fiada.",
                )
                return
            cliente_id = self.clientes_map[cli_sel]

        lineas = [
            LineaVenta(producto_id=pid, cantidad=datos["cantidad"])
            for pid, datos in self.carrito.items()
        ]

        try:
            venta_id = registrar_venta(
                lineas=lineas, tipo_pago=tipo_pago, cliente_id=cliente_id
            )

            if tipo_pago == "f" and cliente_id is not None:
                os.makedirs("recibos", exist_ok=True)
                datos_cuenta = estado_cuenta_cliente(cliente_id)
                nombre_limpio = datos_cuenta["nombre"].replace(" ", "_")
                ruta_pdf = os.path.join(
                    "recibos", f"Recibo_Venta_{venta_id}_{nombre_limpio}.pdf"
                )
                generar_recibo_pdf(datos_cuenta, ruta_pdf)

                messagebox.showinfo(
                    "Venta fiada registrada",
                    f"Venta #{venta_id} guardada.\nRecibo PDF generado en:\n{ruta_pdf}",
                )
                if os.name == "nt":
                    os.startfile(ruta_pdf)
            else:
                messagebox.showinfo(
                    "Venta registrada", f"Venta #{venta_id} guardada correctamente."
                )

            self.carrito.clear()
            self.var_buscar_prod.set("")
            self._refrescar_tabla_carrito()
            self.recargar_catalogos()
        except ValueError as e:
            messagebox.showerror("Error en la venta", str(e))
        except Exception as e:
            messagebox.showerror("Error inesperado", str(e))

    def _abrir_modal_cliente_rapido(self):
        modal = tk.Toplevel(self)
        modal.title("Nuevo Cliente Rápido")
        modal.geometry("330x190")
        modal.resizable(False, False)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        frame = ttk.Frame(modal, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Nombre:").grid(row=0, column=0, sticky="w", pady=5)
        entry_nombre = ttk.Entry(frame, width=25)
        entry_nombre.grid(row=0, column=1, pady=5)
        entry_nombre.focus()

        ttk.Label(frame, text="Teléfono (opcional):").grid(
            row=1, column=0, sticky="w", pady=5
        )
        entry_tel = ttk.Entry(frame, width=25)
        entry_tel.grid(row=1, column=1, pady=5)

        def guardar():
            try:
                nombre = entry_nombre.get().strip()
                telefono = entry_tel.get().strip() or None
                if not nombre:
                    raise ValueError("El nombre del cliente no puede estar vacío.")

                nuevo_id = crear_cliente(nombre=nombre, telefono=telefono)
                if nuevo_id is None:
                    raise ValueError(
                        "No se pudo crear el cliente. Verifica que el teléfono no esté repetido."
                    )

                modal.destroy()
                self.recargar_catalogos()

                # Selecciona automáticamente al cliente recién creado en el Combobox
                etiqueta_nueva = f"{nuevo_id} - {nombre}"
                if etiqueta_nueva in self.clientes_map:
                    self.combo_cliente.set(etiqueta_nueva)

            except ValueError as e:
                messagebox.showerror("Dato inválido", str(e), parent=modal)
            except Exception as e:
                messagebox.showerror("Error inesperado", str(e), parent=modal)

        ttk.Button(frame, text="Guardar y Seleccionar", command=guardar).grid(
            row=2, column=0, columnspan=2, pady=15
        )
