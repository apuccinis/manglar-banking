def test_health(cliente_http):
    r = cliente_http.get("/health")
    assert r.status_code == 200
    assert r.json()["servicio"] == "Manglar"


def test_login_correcto_devuelve_token_y_permisos(cliente_http, token):
    cabeceras = token("cajero.bogota")
    r = cliente_http.get("/api/v1/auth/yo", headers=cabeceras)
    assert r.status_code == 200
    assert r.json()["rol"] == "CAJERO"
    assert "OPERAR_CAJA" in r.json()["permisos"]


def test_login_con_contrasena_incorrecta_responde_401(cliente_http):
    r = cliente_http.post("/api/v1/auth/login", json={"username": "cajero.bogota", "contrasena": "x"})
    assert r.status_code == 401
    assert r.json()["codigo"] == "CREDENCIALES_INVALIDAS"


def test_sin_token_responde_401(cliente_http):
    assert cliente_http.get("/api/v1/auth/yo").status_code == 401
