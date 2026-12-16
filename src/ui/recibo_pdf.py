from datetime import datetime
from fpdf import FPDF
from src.ui.helpers import centavos_a_pesos

def generar_recibo_pdf(estado_cuenta: dict, ruta_salida: str):
    """Genera un comprobante PDF con el estado de cuenta y compras fiadas del cliente."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "CajaFacil - Comprobante de Fiado", ln=True, align="C")

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Fecha de emision: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "Datos del Cliente", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Cliente: {estado_cuenta['nombre']} (ID #{estado_cuenta['cliente_id']})", ln=True)
    pdf.cell(0, 6, f"Telefono: {estado_cuenta['telefono']}", ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "Historial de Compras a Credito", ln=True)
    pdf.set_font("Helvetica", "", 9)

    if not estado_cuenta["compras_fiadas"]:
        pdf.cell(0, 6, "Sin compras fiadas registradas.", ln=True)
    else:
        for compra in estado_cuenta["compras_fiadas"]:
            total_str = centavos_a_pesos(int(compra["total"]), incluir_simbolo=False)
            pdf.set_font("Helvetica", "B", 9.5)
            pdf.cell(0, 6, f"Venta #{compra['venta_id']}  |  {compra['fecha']}  |  Total: RD$ {total_str}", ln=True)
            pdf.set_font("Helvetica", "", 9)
            for prod_nombre, cant, precio_unit in compra["items"]:
                sub_str = centavos_a_pesos(int(cant * precio_unit), incluir_simbolo=False)
                pdf.cell(0, 5, f"   - {cant}x {prod_nombre} (RD$ {sub_str})", ln=True)
            pdf.ln(1)

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "Abonos Realizados", ln=True)
    pdf.set_font("Helvetica", "", 9)

    if not estado_cuenta["abonos"]:
        pdf.cell(0, 6, "No hay abonos registrados.", ln=True)
    else:
        for aid, fecha, monto, nota in estado_cuenta["abonos"]:
            monto_str = centavos_a_pesos(int(monto), incluir_simbolo=False)
            detalle_nota = f" - {nota}" if nota else ""
            pdf.cell(0, 5, f"Abono #{aid}  |  {fecha}  |  RD$ {monto_str}{detalle_nota}", ln=True)

    pdf.ln(6)
    saldo_str = centavos_a_pesos(int(estado_cuenta["saldo_actual"]), incluir_simbolo=False)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, f"SALDO PENDIENTE A PAGAR: RD$ {saldo_str}", border=1, ln=True, align="C")

    pdf.ln(12)
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(0, 6, "Firma del cliente: ___________________________", ln=True, align="R")

    pdf.output(ruta_salida)