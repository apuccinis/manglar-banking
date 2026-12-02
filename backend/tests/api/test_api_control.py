"""Control y analítica por la API (fase 3): contabilidad, auditoría, alertas y BI."""

from sqlalchemy import text

from tests.api.test_api_nucleo import preparar_cuenta


def test_balance_de_prueba_cuadra_y_libro_diario(cliente_http, token):
    _, numero = preparar_cuenta(cliente_http, token, saldo="2500000.00")
    cliente_http.post(
        "/api/v1/operaciones/retiros", headers=token("cajero.bogota"), json={"numero_cuenta": numero, "valor": "300000"}
    )
    director = token("director.financiero")
    b = cliente_http.get("/api/v1/contabilidad/balance-prueba", headers=director).json()
    assert b["cuadra"] is True
    assert b["total_debitos"] == b["total_creditos"] == "2800000.00"
    caja = next(f for f in b["filas"] if f["cuenta_puc"] == "110505")
    assert caja["saldo_deudor"] == "2200000.00"
    ahorro = next(f for f in b["filas"] if f["cuenta_puc"] == "211005")
    assert ahorro["saldo_acreedor"] == "2200000.00"
    libro = cliente_http.get("/api/v1/contabilidad/libro-diario", headers=director).json()
    assert libro["total"] == 4
    assert cliente_http.get("/api/v1/contabilidad/balance-prueba", headers=token("cajero.bogota")).status_code == 403


def test_verificacion_detecta_el_primer_registro_alterado(cliente_http, token, contenedor):
    preparar_cuenta(cliente_http, token)
    auditor = token("auditor")
    r = cliente_http.get("/api/v1/auditoria/verificacion", headers=auditor).json()
    assert r["integra"] is True and r["total_registros"] == 3

    # Alguien modifica directamente en la BD el detalle del segundo registro.
    with contenedor.motor.begin() as con:
        con.execute(text("UPDATE registro_auditoria SET usuario = 'intruso' WHERE id_evento = 2"))

    r = cliente_http.get("/api/v1/auditoria/verificacion", headers=auditor).json()
    assert r["integra"] is False
    assert r["id_primer_alterado"] == 2
    pagina = cliente_http.get("/api/v1/auditoria", headers=auditor, params={"entidad": "Cliente"}).json()
    assert pagina["total"] == 1 and pagina["elementos"][0]["accion"] == "VINCULAR"


def test_bandeja_de_alertas_aml_y_atencion(cliente_http, token):
    preparar_cuenta(cliente_http, token, saldo="15000000.00")  # efectivo ≥ umbral AML
    riesgos = token("oficial.riesgos")
    p = cliente_http.get("/api/v1/riesgos/alertas", headers=riesgos, params={"tipo": "AML"}).json()
    assert p["total"] == 1
    id_alerta = p["elementos"][0]["alerta"]["id_evaluacion"]
    r = cliente_http.post(
        f"/api/v1/riesgos/alertas/{id_alerta}/atender", headers=riesgos, json={"nota": "Soporte de origen de fondos"}
    )
    assert r.json()["estado_alerta"] == "ATENDIDA"
    assert cliente_http.get("/api/v1/riesgos/alertas", headers=riesgos).json()["total"] == 0


def test_tablero_y_exportacion_al_data_lake(cliente_http, token, contenedor):
    preparar_cuenta(cliente_http, token, saldo="1000000.00")
    director = token("director.financiero")
    t = cliente_http.get("/api/v1/bi/tablero", headers=director).json()
    assert t["depositos_ahorro"] == "1000000.00"
    assert t["clientes_por_ciudad"] == {"Bogotá": 1}
    r = cliente_http.post("/api/v1/bi/exportaciones", headers=director).json()
    assert len(r["archivos"]) == 4 and r["registros"] >= 2
    rutas = [a["ruta"] for a in cliente_http.get("/api/v1/bi/data-lake", headers=director).json()]
    assert any(ruta.startswith("curado/clientes/fecha=") for ruta in rutas)
    assert any(ruta.startswith("eventos/") for ruta in rutas)  # aterrizaje de eventos por el consumidor BI
