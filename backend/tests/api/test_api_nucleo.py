"""Flujo de punta a punta por la API contra SQLite en memoria (fase 1)."""

from decimal import Decimal

from sqlalchemy import text


def vincular(cliente_http, cabeceras, numero="1020304050", tipo="PN", tipo_doc="CC", nombre="Ana Pérez"):
    return cliente_http.post(
        "/api/v1/clientes",
        headers=cabeceras,
        json={
            "tipo_cliente": tipo,
            "tipo_documento": tipo_doc,
            "numero_documento": numero,
            "nombre_razon_social": nombre,
            "ciudad": "Bogotá",
            "email": "ana@correo.example",
        },
    )


def preparar_cuenta(cliente_http, token, numero="1020304050", saldo="500000.00"):
    asesor, cajero = token("asesor.bogota"), token("cajero.bogota")
    r = vincular(cliente_http, asesor, numero)
    assert r.status_code == 201, r.text
    id_cliente = r.json()["cliente"]["id_cliente"]
    r = cliente_http.post("/api/v1/cuentas", headers=asesor, json={"id_cliente": id_cliente, "tipo": "AHORRO"})
    assert r.status_code == 201, r.text
    numero_cuenta = r.json()["numero_cuenta"]
    r = cliente_http.post(
        "/api/v1/operaciones/consignaciones", headers=cajero, json={"numero_cuenta": numero_cuenta, "valor": saldo}
    )
    assert r.status_code == 201, r.text
    return id_cliente, numero_cuenta


def test_vinculacion_apertura_consignacion_y_consulta(cliente_http, token):
    id_cliente, numero = preparar_cuenta(cliente_http, token)
    r = cliente_http.get(f"/api/v1/clientes/{id_cliente}/productos", headers=token("asesor.bogota"))
    assert r.status_code == 200
    cuenta = r.json()["cuentas"][0]
    assert cuenta["saldo_disponible"] == "500000.00"  # dinero exacto como texto
    r = cliente_http.get(f"/api/v1/cuentas/{numero}/movimientos", headers=token("cajero.bogota"))
    assert r.json()["total"] == 1
    assert r.json()["movimientos"][0]["tipo"] == "CONSIGNACION"


def test_documento_en_lista_restrictiva_responde_422(cliente_http, token):
    r = vincular(cliente_http, token("asesor.bogota"), "79999001")
    assert r.status_code == 422
    assert r.json()["codigo"] == "CLIENTE_EN_LISTA_RESTRICTIVA"


def test_retiro_sin_saldo_responde_422_con_codigo(cliente_http, token):
    _, numero = preparar_cuenta(cliente_http, token, saldo="1000.00")
    r = cliente_http.post(
        "/api/v1/operaciones/retiros", headers=token("cajero.bogota"), json={"numero_cuenta": numero, "valor": "5000"}
    )
    assert r.status_code == 422
    assert r.json()["codigo"] == "SALDO_INSUFICIENTE"


def test_auditor_no_puede_operar_caja(cliente_http, token):
    _, numero = preparar_cuenta(cliente_http, token)
    r = cliente_http.post(
        "/api/v1/operaciones/retiros", headers=token("auditor"), json={"numero_cuenta": numero, "valor": "1"}
    )
    assert r.status_code == 403


def test_valor_con_mas_de_dos_decimales_se_rechaza(cliente_http, token):
    _, numero = preparar_cuenta(cliente_http, token)
    r = cliente_http.post(
        "/api/v1/operaciones/consignaciones",
        headers=token("cajero.bogota"),
        json={"numero_cuenta": numero, "valor": "10.001"},
    )
    assert r.status_code == 422
    assert r.json()["codigo"] == "VALIDACION"


def test_partida_doble_se_cumple_en_toda_la_base(cliente_http, token, contenedor):
    _, n1 = preparar_cuenta(cliente_http, token, "1020304050", "800000.00")
    _, n2 = preparar_cuenta(cliente_http, token, "1030405060", "100000.00")
    cajero = token("cajero.bogota")
    cliente_http.post("/api/v1/operaciones/retiros", headers=cajero, json={"numero_cuenta": n1, "valor": "12345.67"})
    with contenedor.motor.connect() as con:
        d, c = con.execute(text("SELECT SUM(debito), SUM(credito) FROM asiento_contable")).one()
        sin_asientos = con.execute(
            text(
                "SELECT COUNT(*) FROM transaccion t WHERE NOT EXISTS "
                "(SELECT 1 FROM asiento_contable a WHERE a.id_transaccion = t.id_transaccion)"
            )
        ).scalar()
    assert d == c and Decimal(d) > 0
    assert sin_asientos == 0  # Transaccion 1 — 1..* AsientoContable
