"""Gobierno, canales y cartera por la API (fase 4)."""

from tests.api.test_api_nucleo import preparar_cuenta


def test_canal_deshabilitado_rechaza_y_se_puede_rehabilitar(cliente_http, token):
    preparar_cuenta(cliente_http, token)
    admin = token("admin.ti")
    r = cliente_http.patch("/api/v1/canales/OFICINA", headers=admin, json={"habilitado": False})
    assert r.status_code == 200 and r.json()["habilitado"] is False
    r = cliente_http.post(
        "/api/v1/operaciones/consignaciones",
        headers=token("cajero.bogota"),
        json={"numero_cuenta": "400000000001", "valor": "1000"},
    )
    assert r.status_code == 422 and r.json()["codigo"] == "CANAL_DESHABILITADO"
    cliente_http.patch("/api/v1/canales/OFICINA", headers=admin, json={"habilitado": True})
    assert cliente_http.get("/api/v1/canales", headers=token("cajero.bogota")).status_code == 403


def test_oficial_de_seguridad_crea_y_desactiva_usuarios(cliente_http, token):
    seguridad = token("oficial.seguridad")
    r = cliente_http.post(
        "/api/v1/usuarios",
        headers=seguridad,
        json={
            "username": "cajero.nuevo",
            "nombre": "Cajero Nuevo",
            "rol": "CAJERO",
            "contrasena_inicial": "Clave2026!",
            "ciudad": "Cali",
        },
    )
    assert r.status_code == 201, r.text
    id_usuario = r.json()["id_usuario"]
    assert (
        cliente_http.post(
            "/api/v1/auth/login", json={"username": "cajero.nuevo", "contrasena": "Clave2026!"}
        ).status_code
        == 200
    )
    cliente_http.patch(f"/api/v1/usuarios/{id_usuario}", headers=seguridad, json={"activo": False})
    assert (
        cliente_http.post(
            "/api/v1/auth/login", json={"username": "cajero.nuevo", "contrasena": "Clave2026!"}
        ).status_code
        == 401
    )
    assert cliente_http.get("/api/v1/usuarios", headers=token("cajero.bogota")).status_code == 403


def test_reportes_regulatorios_generan_csv(cliente_http, token, contenedor):
    preparar_cuenta(cliente_http, token)
    riesgos = token("oficial.riesgos")
    for tipo in ("SFC_CAPTACIONES", "SFC_CARTERA", "DIAN_EXOGENA"):
        r = cliente_http.post(f"/api/v1/reportes/{tipo}", headers=riesgos)
        assert r.status_code == 201, r.text
    archivos = cliente_http.get("/api/v1/reportes", headers=riesgos).json()
    assert len(archivos) == 3
    contenido = (contenedor.config.dir_salidas / archivos[-1]["archivo"]).read_text(encoding="utf-8")
    assert contenido.startswith("fecha_corte;")


def test_estado_de_plataforma_y_cartera(cliente_http, token):
    preparar_cuenta(cliente_http, token)
    estado = cliente_http.get("/api/v1/plataforma/estado", headers=token("admin.ti")).json()
    assert estado["estado"] == "OPERATIVO"
    assert estado["base_datos"]["filas_por_tabla"]["cliente"] == 1
    assert "TransaccionRegistrada" in estado["bus_eventos"]
    cartera = cliente_http.get("/api/v1/cartera", headers=token("analista.bogota")).json()
    assert [f["rango"] for f in cartera["rangos"]] == ["Al día", "1-30", "31-60", "61-90", ">90"]
