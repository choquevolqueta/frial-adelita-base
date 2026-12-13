"""Esquemas Pydantic de entrada y salida de la API."""

from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=3,
        max_length=500,
        description="Pregunta de la persona en lenguaje natural.",
        examples=["¿Hacen delivery a Chasquipampa?"],
    )
    k: int | None = Field(
        default=None,
        ge=1,
        le=8,
        description="Cantidad de chunks a recuperar (opcional).",
    )


class Cita(BaseModel):
    numero: int = Field(description="Número que aparece entre corchetes, ej. [1]")
    fuente: str = Field(description="Archivo del corpus de donde salió el fragmento")
    fragmento: str = Field(description="Extracto del chunk recuperado")


class Metricas(BaseModel):
    tiempo_ms: dict[str, float] | None = Field(
        default=None, description="Latencia por etapa"
    )
    tiempo_total_ms: float
    tokens: dict[str, int] | None = Field(
        default=None, description="Tokens de entrada, salida y totales"
    )
    costo_estimado_usd: float | None = None
    k: int | None = Field(default=None, description="Chunks solicitados")
    chunks_descartados: int | None = Field(
        default=None, description="Chunks descartados por seguridad"
    )
    version_prompt: str


class Respuesta(BaseModel):
    respuesta: str
    fuentes: list[str]
    citas: list[Cita] = Field(default_factory=list)
    metricas: Metricas | None = None
