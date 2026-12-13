from datetime import date, datetime, time, timedelta

import pytest

from src import config, datos
from src.datos import ZONA_BOLIVIA
from src.datos_dummy import crear_db


@pytest.fixture
def db_dummy(tmp_path, monkeypatch):
    ruta = tmp_path / "frial_adelita.db"
    crear_db(ruta)
    monkeypatch.setattr(config, "DB_DATOS", ruta)
    return ruta


def _fecha_para_dia(dia_semana: str) -> date:
    base = date(2026, 12, 14)  # lunes
    return base + timedelta(days=datos.DIAS.index(dia_semana))


def test_leer_precios(db_dummy):
    precios = datos.leer_precios()
    assert precios
    for producto in precios:
        assert producto["corte"]
        assert float(producto["precio_bs_kg"]) > 0


def test_leer_horarios(db_dummy):
    horarios = datos.leer_horarios()
    assert horarios
    assert set(horarios) <= set(datos.DIAS)
    for horario in horarios.values():
        assert "abre" in horario
        assert "cierra" in horario
        assert "activo" in horario


def test_estado_local_abierto(db_dummy):
    horarios = datos.leer_horarios()
    activos = [
        (dia, horario)
        for dia, horario in horarios.items()
        if horario.get("activo") and horario.get("abre")
    ]
    if not activos:
        pytest.skip("No hay días activos en los datos actuales")
    dia, horario = activos[0]
    apertura = time.fromisoformat(horario["abre"])
    ahora = datetime.combine(
        _fecha_para_dia(dia), apertura, tzinfo=ZONA_BOLIVIA
    ) + timedelta(minutes=30)
    estado = datos.estado_local(ahora)
    assert "abierto" in estado
    assert horario["cierra"] in estado


def test_estado_local_antes_de_abrir(db_dummy):
    horarios = datos.leer_horarios()
    activos = [
        (dia, horario)
        for dia, horario in horarios.items()
        if horario.get("activo") and horario.get("abre")
    ]
    if not activos:
        pytest.skip("No hay días activos en los datos actuales")
    dia, horario = activos[0]
    apertura = time.fromisoformat(horario["abre"])
    if apertura.hour == 0 and apertura.minute < 30:
        pytest.skip("No hay margen antes de la apertura")
    ahora = datetime.combine(
        _fecha_para_dia(dia), apertura, tzinfo=ZONA_BOLIVIA
    ) - timedelta(minutes=30)
    estado = datos.estado_local(ahora)
    assert "cerrado" in estado
    assert horario["abre"] in estado


def test_estado_local_dia_cerrado(db_dummy):
    horarios = datos.leer_horarios()
    cerrados = [
        dia for dia, horario in horarios.items() if not horario.get("activo")
    ]
    if not cerrados:
        pytest.skip("No hay días cerrados en los datos actuales")
    ahora = datetime.combine(
        _fecha_para_dia(cerrados[0]), time(12, 0), tzinfo=ZONA_BOLIVIA
    )
    assert "no atiende" in datos.estado_local(ahora)


def test_fecha_especial_cerrada(db_dummy):
    especiales = [
        fila for fila in datos.leer_fechas_especiales() if fila["cerrado"]
    ]
    if not especiales:
        pytest.skip("No hay fechas especiales cerradas en los datos actuales")
    fila = especiales[0]
    fecha = datetime.strptime(fila["fecha"], "%Y-%m-%d").date()
    ahora = datetime.combine(fecha, time(12, 0), tzinfo=ZONA_BOLIVIA)
    estado = datos.estado_local(ahora)
    assert "cerrado" in estado
    if fila["motivo"]:
        assert fila["motivo"] in estado


def test_formatear_datos_negocio(db_dummy):
    texto = datos.formatear_datos_negocio()
    assert "Precios de referencia" in texto
    assert "Horario de hoy" in texto
    assert "Estado ahora" in texto


def test_base_inexistente_no_rompe(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_DATOS", tmp_path / "no-existe.db")
    texto = datos.formatear_datos_negocio()
    assert "No hay precios cargados" in texto
    assert "sin horario cargado" in texto
    assert "no atiende" in texto
