import json
import time

from src.metricas import (
    calcular_costo,
    guardar_jsonl,
    medir,
    resumir_uso,
)


def test_medir_guarda_la_etapa():
    tiempos = {}
    with medir(tiempos, "busqueda"):
        time.sleep(0.01)
    assert "busqueda" in tiempos
    assert tiempos["busqueda"] >= 0.01


def test_calcular_costo_con_tarifas_por_defecto():
    # 1M entrada + 1M salida = 0.75 + 3.75 = 4.5 USD
    assert calcular_costo(1_000_000, 1_000_000) == 4.5


def test_calcular_costo_con_tarifas_explicitas():
    assert calcular_costo(1_000_000, 1_000_000, 1.0, 2.0) == 3.0


def test_resumir_uso_sin_datos():
    assert resumir_uso(None) == (None, None)
    assert resumir_uso({}) == (None, None)


def test_resumir_uso_con_tokens():
    tokens, costo = resumir_uso(
        {"input_tokens": 1000, "output_tokens": 500, "total_tokens": 1500}
    )
    assert tokens == {"entrada": 1000, "salida": 500, "total": 1500}
    assert costo is not None and costo > 0


def test_guardar_jsonl_escribe_una_linea(tmp_path):
    ruta = guardar_jsonl({"pregunta": "¿Hacen delivery?"}, "test.jsonl", tmp_path)
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    assert len(lineas) == 1
    assert json.loads(lineas[0])["pregunta"] == "¿Hacen delivery?"
