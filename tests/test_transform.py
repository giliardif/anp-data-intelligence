import pandas as pd
import pytest

from transform import clean, load_raw_csv


def row(**updates):
    item = dict(data_coleta="10/09/2026", preco_venda="6,49", municipio=" Recife ",
                produto=" GASOLINA ", estado=" pe ", cnpj="00123456000199", razao_social="Posto Exemplo")
    return {**item, **updates}


def test_normalizes_decimal_date_state_and_deduplicates():
    result = clean(pd.DataFrame([row(), row()]))
    assert len(result) == 1
    assert result.iloc[0].preco_venda == 6.49
    assert result.iloc[0].data_coleta == pd.Timestamp("2026-09-10")
    assert result.iloc[0].estado == "PE"
    assert result.iloc[0].cnpj == "00123456000199"


@pytest.mark.parametrize("updates", [
    {"preco_venda": "0"}, {"preco_venda": "-1"}, {"preco_venda": "inf"},
    {"preco_venda": "texto"}, {"data_coleta": "invalida"},
    {"estado": "XX"}, {"municipio": " "}, {"cnpj": None},
])
def test_rejects_invalid_observations(updates):
    assert clean(pd.DataFrame([row(**updates)])).empty


def test_reports_missing_required_columns():
    with pytest.raises(ValueError, match="estado"):
        clean(pd.DataFrame([row()]).drop(columns="estado"))


def test_preserves_cnpj_leading_zeros_on_csv_read(tmp_path):
    path = tmp_path / "anp.csv"
    path.write_text("CNPJ da Revenda;Valor de Venda\n00123456000199;6,49\n", encoding="latin1")
    result = load_raw_csv(path)
    assert result.iloc[0]["CNPJ da Revenda"] == "00123456000199"
    assert result.iloc[0]["Valor de Venda"] == 6.49
