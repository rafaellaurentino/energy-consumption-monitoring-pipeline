"""
Contrato de Dados: definição de colunas obrigatórias e limites físicos
para o pipeline de monitoramento de consumo energético
"""

# Colunas críticas (a ausência de qualquer aborta o pipeline)
REQUIRED_COLUMNS: list[str] = [
    "date",
    "Appliances",
    "lights",
    "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9",
    "RH_1", "RH_2", "RH_3", "RH_4", "RH_5", "RH_6", "RH_7", "RH_8", "RH_9",
    "T_out",
    "Press_mm_hg",
    "RH_out",
    "Windspeed",
    "Visibility",
    "Tdewpoint",
]

# Colunas críticas que não aceitam valores nulos (NaN/NaT)
CRITICAL_NON_NULL_COLUMNS: list[str] = ['date', 'Appliances', 'lights']


# Faixas críticas de consumo (violação abortam pipeline)

CONSUMPTION_RANGES: dict[str, tuple[float, float]] = {
    "Appliances": (1.0, 5000.0),  # Wh por 10 min
    "lights": (0.0, 500.0)  # Wh por 10 min
}

# Faixas fisicas de sensores ambientais (violações geram WARNING e viram NaN )
INDOOR_TEMP_COLS: list[str] = ['T1', 'T2', 'T3', 'T4', 'T5', 'T7', 'T8', 'T9']
OUTDOOR_TEMP_COLS: list[str] = ['T6', 'T_out']
HUMIDITY_COLS: list[str] = [
    "RH_1", "RH_2", "RH_3", "RH_4", "RH_5", "RH_6", "RH_7", "RH_8", "RH_9", "RH_out"
]

SENSOR_RANGES: dict[str, tuple[float, float]] = {
    **{col: (5.0, 45.0) for col in INDOOR_TEMP_COLS},
    **{col: (-25.0, 45.0) for col in OUTDOOR_TEMP_COLS},
    **{col: (0.0, 100.0) for col in HUMIDITY_COLS},
}
