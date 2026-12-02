"""Flujo de crédito y CDT por la API contra SQLite en memoria (fase 2)."""

from tests.api.test_api_nucleo import preparar_cuenta


def test_flujo_de_credito_con_atribuciones(cliente_http, token):
    id_cliente, numero = preparar_cuenta(cliente_http, token, saldo="5000000.00")
    asesor, analista, gerente = token("asesor.bogota"), token("analista.bogota"), token("gerente.bogota")

    r = cliente_http.get(
        "/api/v1/creditos/simulacion",
        headers=asesor,
        params={"linea": "LIBRE_INVERSION", "monto": "80000000", "plazo_meses": 24},
    )
    assert r.status_code == 200 and len(r.json()["tabla"]) == 24

    r = cliente_http.post(
        "/api/v1/creditos",
        headers=asesor,
        json={"id_cliente": id_cliente, "linea": "LIBRE_INVERSION", "monto": "80000000", "plazo_meses": 24},
    )
    assert r.status_code == 201, r.text
    id_credito = r.json()["id_credito"]

    r = cliente_http.post(f"/api/v1/creditos/{id_credito}/evaluacion", headers=analista)
    assert r.status_code == 200 and r.json()["evaluacion"]["puntaje"] is not None

    r = cliente_http.post(f"/api/v1/creditos/{id_credito}/decision", headers=analista, json={"aprobar": True})
    assert r.status_code == 422 and r.json()["codigo"] == "EXCEDE_ATRIBUCION"

    r = cliente_http.post(f"/api/v1/creditos/{id_credito}/decision", headers=gerente, json={"aprobar": True})
    assert r.status_code == 200 and r.json()["estado"] == "APROBADO"

    r = cliente_http.post(f"/api/v1/creditos/{id_credito}/desembolso", headers=analista, json={"numero_cuenta": numero})
    assert r.status_code == 200, r.text
    assert len(r.json()["cuotas"]) == 24
    assert r.json()["credito"]["estado"] == "DESEMBOLSADO"

    r = cliente_http.post(
        f"/api/v1/creditos/{id_credito}/pagos", headers=token("cajero.bogota"), json={"numero_cuenta": numero}
    )
    assert r.status_code == 200, r.text
    assert r.json()["cuota"]["estado"] == "PAGADA"

    bandeja = cliente_http.get("/api/v1/creditos", headers=analista, params={"estado": ["AL_DIA"]})
    assert [i["credito"]["id_credito"] for i in bandeja.json()] == [id_credito]


def test_constituir_cdt_y_cierre_diario(cliente_http, token):
    id_cliente, numero = preparar_cuenta(cliente_http, token, saldo="3000000.00")
    r = cliente_http.get("/api/v1/cdts/tasas", headers=token("asesor.bogota"))
    assert r.json()[0]["plazo_desde_dias"] == 30
    r = cliente_http.post(
        "/api/v1/cdts",
        headers=token("asesor.bogota"),
        json={"id_cliente": id_cliente, "numero_cuenta": numero, "monto": "2000000", "plazo_dias": 90},
    )
    assert r.status_code == 201, r.text
    assert r.json()["tasa_ea"] == "9.9000"

    r = cliente_http.post("/api/v1/batch/cierre-diario", headers=token("admin.ti"), json={})
    assert r.status_code == 200 and "Intereses de ahorro causados: 1 cuentas" in r.json()["resumen"]
    assert cliente_http.post("/api/v1/batch/cierre-diario", headers=token("cajero.bogota"), json={}).status_code == 403
