import pandas as pd
import pytest

from src.validation.validator import validate_energy_data


@pytest.fixture
def valid_df() -> pd.DataFrame:
    """Cria um mini DataFrame válido na memória para servir de base nos testes."""
    return pd.DataFrame({
        "date": ["2016-01-11 17:00:00", "2016-01-11 17:10:00"],
        "Appliances": [60, 50],
        "lights": [30, 0],
        "T1": [19.89, 19.90], "T2": [19.2, 19.2], "T3": [19.79, 19.8],
        "T4": [19.0, 19.0], "T5": [17.16, 17.2], "T6": [7.02, 6.8],
        "T7": [17.2, 17.2], "T8": [18.2, 18.2], "T9": [17.03, 17.0],
        "RH_1": [47.59, 46.69], "RH_2": [44.79, 44.72], "RH_3": [44.73, 44.79],
        "RH_4": [45.56, 45.99], "RH_5": [55.2, 55.2], "RH_6": [84.25, 84.06],
        "RH_7": [41.62, 41.56], "RH_8": [48.9, 48.86], "RH_9": [45.53, 45.56],
        "T_out": [6.6, 6.48],
        "Press_mm_hg": [733.5, 733.6],
        "RH_out": [92.0, 92.0],
        "Windspeed": [7.0, 6.66],
        "Visibility": [63.0, 59.16],
        "Tdewpoint": [5.3, 5.2],
    })


def test_valid_data_passes(valid_df: pd.DataFrame) -> None:
    """Garante que dados limpos passam sem erro e convertem 'date' para datetime."""
    result = validate_energy_data(valid_df)
    assert len(result) == 2
    assert pd.api.types.is_datetime64_any_dtype(result["date"])


def test_missing_column_raises_error(valid_df: pd.DataFrame) -> None:
    """Garante que a falta de uma coluna obrigatória aborta com ValueError."""
    broken_df = valid_df.drop(columns=["Appliances"])
    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        validate_energy_data(broken_df)


def test_negative_consumption_raises_error(valid_df: pd.DataFrame) -> None:
    """Garante que consumo negativo (-50 Wh) aborta o pipeline."""
    valid_df.loc[0, "Appliances"] = -50
    with pytest.raises(ValueError, match="Violação física crítica"):
        validate_energy_data(valid_df)


def test_absurd_temperature_becomes_nan_without_crashing(valid_df: pd.DataFrame) -> None:
    """Garante que temperatura fora da faixa (80°C) vira NaN mas não derruba o pipeline."""
    valid_df.loc[0, "T1"] = 80.0
    result = validate_energy_data(valid_df)
    assert pd.isna(result.loc[0, "T1"])
    assert len(result) == 2


def test_duplicate_timestamp_is_removed(valid_df: pd.DataFrame) -> None:
    """Garante que timestamps duplicados são deduplicados mantendo o primeiro."""
    valid_df.loc[1, "date"] = valid_df.loc[0, "date"]
    result = validate_energy_data(valid_df)
    assert len(result) == 1