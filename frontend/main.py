"""Frontend Gradio para la API RAG de Frial Adelita.

El navegador habla solo con Gradio; Gradio llama a la API por la red interna
de Docker (API_URL=http://api:8000). Así la API key nunca llega al navegador.
"""

import os

import gradio as gr
import httpx

API_URL = os.getenv("API_URL", "http://api:8000").rstrip("/")
TIMEOUT = float(os.getenv("API_TIMEOUT", "180"))


def _tema_oscuro() -> gr.Theme:
    """Tema oscuro con acento rosa/rojo (carnicería) y grises zinc.

    Se fijan los tokens claros y oscuros al mismo fondo oscuro para que la
    interfaz se vea oscura aunque Gradio detecte un sistema en modo claro.
    """
    return gr.themes.Soft(
        primary_hue=gr.themes.colors.rose,
        secondary_hue=gr.themes.colors.orange,
        neutral_hue=gr.themes.colors.zinc,
    ).set(
        body_background_fill="#0b0d12",
        body_background_fill_dark="#0b0d12",
        background_fill_primary="#11141b",
        background_fill_primary_dark="#11141b",
        background_fill_secondary="#161a23",
        background_fill_secondary_dark="#161a23",
        block_background_fill="#151922",
        block_background_fill_dark="#151922",
        panel_background_fill="#11141b",
        panel_background_fill_dark="#11141b",
        body_text_color="#e5e7eb",
        body_text_color_dark="#f3f4f6",
        block_label_text_color="#d1d5db",
        block_label_text_color_dark="#e5e7eb",
        block_border_color="#2a3140",
        block_border_color_dark="#2a3140",
        border_color_primary="#2a3140",
        border_color_primary_dark="#2a3140",
        border_color_accent="#f43f5e",
        border_color_accent_dark="#f43f5e",
        input_background_fill="#0f131b",
        input_background_fill_dark="#0f131b",
        input_border_color="#2f3848",
        input_border_color_dark="#2f3848",
        button_primary_background_fill="#e11d48",
        button_primary_background_fill_dark="#e11d48",
        button_primary_background_fill_hover="#be123c",
        button_primary_background_fill_hover_dark="#be123c",
        button_primary_text_color="#ffffff",
        button_primary_text_color_dark="#ffffff",
        button_secondary_background_fill="#1f2937",
        button_secondary_background_fill_dark="#1f2937",
        button_secondary_text_color="#f3f4f6",
        button_secondary_text_color_dark="#f3f4f6",
    )


CSS_OSCURO = """
.gradio-container {
    background: radial-gradient(circle at 50% 0%, #231521 0%, #0b0d12 48%) !important;
    min-height: 100vh;
}
.gradio-container .prose h1,
.gradio-container h1 {
    color: #fdf2f8 !important;
    letter-spacing: -0.02em;
}
.gradio-container .prose p {
    color: #cbd5e1;
}
footer {
    display: none !important;
}
"""

# Fuerza el modo oscuro por el parámetro oficial __theme=dark de Gradio antes
# de que cargue la app. El tema además ya trae todos los tokens oscuros.
HEAD_OSCURO = """
<script>
  (function () {
    try {
      var url = new URL(window.location.href);
      if (url.searchParams.get("__theme") !== "dark") {
        url.searchParams.set("__theme", "dark");
        window.history.replaceState(null, "", url.toString());
      }
      document.documentElement.classList.add("dark");
    } catch (e) {}
  })();
</script>
"""


def _formatear_respuesta(datos: dict) -> str:
    lineas = [str(datos.get("respuesta", "")).strip()]

    fuentes = datos.get("fuentes") or []
    if fuentes:
        lineas.append("\n**Fuentes:** " + ", ".join(f"`{fuente}`" for fuente in fuentes))

    citas = datos.get("citas") or []
    if citas:
        lineas.append("\n**Citas:**")
        for cita in citas:
            lineas.append(
                f"- [{cita.get('numero')}] `{cita.get('fuente')}` — "
                f"{cita.get('fragmento', '')}"
            )

    metricas = datos.get("metricas") or {}
    tokens = metricas.get("tokens") or {}
    if metricas:
        lineas.append(
            "\n*Latencia: "
            f"{metricas.get('tiempo_total_ms', '?')} ms · "
            f"Tokens: {tokens.get('total', '?')} · "
            f"Costo: {metricas.get('costo_estimado_usd', '?')} USD*"
        )

    return "\n".join(lineas)


def _formatear_error(respuesta: httpx.Response) -> str:
    try:
        datos = respuesta.json()
    except ValueError:
        return f"⚠️ Error {respuesta.status_code} de la API."

    codigo = datos.get("codigo", "error")
    mensaje = datos.get("mensaje", "No se pudo completar la consulta.")
    texto = f"⚠️ **{codigo}**: {mensaje}"

    if codigo == "indice_no_disponible":
        texto += (
            "\n\nEl contenedor de la API indexa el corpus al arrancar. "
            "Revisá los logs con `docker compose logs api`."
        )
    return texto


def responder(mensaje: str, _historial) -> str:
    if not mensaje or not mensaje.strip():
        return (
            "Escribí una pregunta sobre Frial Adelita: productos, precios, "
            "horarios, pagos, reservas o garantías."
        )

    try:
        with httpx.Client(timeout=TIMEOUT, trust_env=False) as cliente:
            respuesta = cliente.post(
                f"{API_URL}/consulta",
                json={"pregunta": mensaje.strip(), "k": 4},
            )
    except httpx.TimeoutException:
        return (
            "⚠️ La API tardó demasiado en responder. Puede ser que Gemini "
            "esté saturado; probá de nuevo en unos segundos o revisá "
            "`MODELO_CHAT` en el `.env`."
        )
    except httpx.RequestError:
        return (
            "⚠️ No se pudo contactar la API. "
            "Revisá que el contenedor `api` esté corriendo."
        )

    if respuesta.status_code >= 400:
        return _formatear_error(respuesta)

    try:
        return _formatear_respuesta(respuesta.json())
    except ValueError:
        return "⚠️ La API devolvió una respuesta que no es JSON."


def main() -> None:
    demo = gr.ChatInterface(
        fn=responder,
        title="Frial Adelita · Asistente de carnes de cerdo",
        description=(
            "Consultá sobre productos, precios, horarios, pagos, reservas y "
            "garantías de Frial Adelita (La Paz). Las respuestas salen del "
            "corpus y de los datos exactos del local."
        ),
        chatbot=gr.Chatbot(
            label="Frial Adelita",
            placeholder=(
                "Hacé una pregunta sobre productos, precios, horarios, "
                "pagos, reservas o garantías."
            ),
        ),
        textbox=gr.Textbox(
            placeholder="Escribí tu pregunta...",
            show_label=False,
            container=False,
        ),
        examples=[
            "¿Hacen delivery?",
            "¿Cuánto cuesta el kilo de pierna?",
            "¿Qué medios de pago aceptan?",
            "¿Cómo reservo un pedido?",
            "¿Cuál es el horario de atención?",
        ],
        examples_label="Preguntas de ejemplo",
        flagging_mode="never",
    )
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        theme=_tema_oscuro(),
        css=CSS_OSCURO,
        head=HEAD_OSCURO,
    )


if __name__ == "__main__":
    main()
