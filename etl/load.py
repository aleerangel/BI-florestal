"""Etapa 3 do ETL (Load): carga do Data Warehouse DuckDB."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from etl.transform import padronizar_projeto


def _carregar_coordenadas(caminho_coords: Path | None) -> pd.DataFrame:
    """Lê e padroniza a tabela de coordenadas dos projetos para enriquecer Dim_Localizacao."""
    if caminho_coords is None:
        caminho_coords = Path(__file__).resolve().parent.parent / "dados" / "publicos" / "projetos_coordenadas.csv"
    if not caminho_coords.exists():
        return pd.DataFrame(columns=["PROJETO", "Latitude", "Longitude"])
    coords = pd.read_csv(caminho_coords)
    coords["PROJETO"] = padronizar_projeto(coords["PROJETO"])
    return (
        coords.groupby("PROJETO", as_index=False)
        .agg(Latitude=("LATITUDE", "first"), Longitude=("LONGITUDE", "first"))
    )


def construir_e_carregar_dw(
    df_inv: pd.DataFrame,
    df_clima: pd.DataFrame,
    caminho_schema: Path,
    caminho_db: Path,
    df_parcelas: pd.DataFrame | None = None,
    df_crescimento: pd.DataFrame | None = None,
    caminho_coords: Path | None = None,
) -> dict[str, int]:
    """Cria as dimensões com surrogate keys, popula o DuckDB e retorna contagens."""
    caminho_db.parent.mkdir(parents=True, exist_ok=True)
    if caminho_db.exists():
        caminho_db.unlink()

    con = duckdb.connect(str(caminho_db))
    con.execute(caminho_schema.read_text(encoding="utf-8"))

    # 1. Dim_Tempo (união de datas do inventário e meses climáticos)
    tempo_inv = df_inv[["Data_Medicao", "ANO_IFC", "Ano", "Mes"]].rename(
        columns={"ANO_IFC": "Ano_IFC"}
    )
    tempo_cli = df_clima[["Data_Medicao", "Ano", "Mes"]].copy()
    tempo_cli["Ano_IFC"] = pd.NA
    tempo_cli = tempo_cli[["Data_Medicao", "Ano_IFC", "Ano", "Mes"]]

    dim_tempo = (
        pd.concat([tempo_inv, tempo_cli], ignore_index=True)
        .drop_duplicates(subset=["Data_Medicao", "Ano_IFC", "Ano", "Mes"])
        .sort_values(["Data_Medicao", "Ano_IFC"], na_position="last")
        .reset_index(drop=True)
    )
    dim_tempo.insert(0, "SK_Tempo", np.arange(1, len(dim_tempo) + 1))

    # 2. Dim_Idade
    dim_idade = (
        df_inv[["IDADE", "Idade_Anos", "Fase_Desenvolvimento", "ROT", "CICLO"]]
        .drop_duplicates()
        .sort_values(["ROT", "CICLO", "IDADE"])
        .reset_index(drop=True)
    )
    dim_idade.insert(0, "SK_Idade", np.arange(1, len(dim_idade) + 1))

    # 3. Dim_Localizacao (inclui âncora por PROJETO para Fato_Clima + Latitude/Longitude/Ano_Plantio)
    loc_inv = (
        df_inv.groupby(["PROJETO", "COD_TALHAO", "TALHAO", "Parcela"], dropna=False, as_index=False)
        .agg({"Area": "first", "AreaCorr": "first", "Ano_Plantio": "first"})
    )
    loc_inv["_is_clima_anchor"] = False

    projetos_clima = pd.DataFrame({"PROJETO": sorted(df_clima["PROJETO"].unique())})
    projetos_clima["COD_TALHAO"] = pd.NA
    projetos_clima["TALHAO"] = pd.NA
    projetos_clima["Parcela"] = pd.NA
    projetos_clima["Area"] = pd.NA
    projetos_clima["AreaCorr"] = pd.NA
    projetos_clima["Ano_Plantio"] = pd.NA
    projetos_clima["_is_clima_anchor"] = True

    coords_df = _carregar_coordenadas(caminho_coords)
    dim_loc_full = (
        pd.concat([loc_inv, projetos_clima], ignore_index=True)
        .merge(coords_df, on="PROJETO", how="left")
        .sort_values(["PROJETO", "_is_clima_anchor", "COD_TALHAO", "Parcela"], na_position="first")
        .reset_index(drop=True)
    )
    dim_loc_full = dim_loc_full[
        [
            "PROJETO",
            "COD_TALHAO",
            "TALHAO",
            "Parcela",
            "Area",
            "AreaCorr",
            "Latitude",
            "Longitude",
            "Ano_Plantio",
            "_is_clima_anchor",
        ]
    ]
    dim_loc_full.insert(0, "SK_Localizacao", np.arange(1, len(dim_loc_full) + 1))
    dim_loc = dim_loc_full.drop(columns=["_is_clima_anchor"])

    # 4. Dim_Silvicultura
    dim_silv = (
        df_inv[["MG", "ESPACAMENTO"]]
        .drop_duplicates()
        .sort_values(["MG", "ESPACAMENTO"])
        .reset_index(drop=True)
    )
    dim_silv.insert(0, "SK_Silvicultura", np.arange(1, len(dim_silv) + 1))

    # 5. Dim_Fuste
    dim_fuste = (
        df_inv[["Cova", "Fuste", "Fila", "Codigos"]]
        .drop_duplicates()
        .sort_values(["Fila", "Cova", "Fuste", "Codigos"])
        .reset_index(drop=True)
    )
    dim_fuste.insert(0, "SK_Fuste", np.arange(1, len(dim_fuste) + 1))

    dim_loc_inv = dim_loc_full[~dim_loc_full["_is_clima_anchor"]][
        ["SK_Localizacao", "PROJETO", "COD_TALHAO", "TALHAO", "Parcela"]
    ]
    dim_loc_proj = dim_loc_full[dim_loc_full["_is_clima_anchor"]][["SK_Localizacao", "PROJETO"]]

    # Fato_Inventario_Fuste
    fato_inv = (
        df_inv.merge(
            dim_tempo,
            left_on=["Data_Medicao", "ANO_IFC", "Ano", "Mes"],
            right_on=["Data_Medicao", "Ano_IFC", "Ano", "Mes"],
            how="left",
        )
        .merge(dim_idade, on=["IDADE", "Idade_Anos", "Fase_Desenvolvimento", "ROT", "CICLO"], how="left")
        .merge(dim_loc_inv, on=["PROJETO", "COD_TALHAO", "TALHAO", "Parcela"], how="left")
        .merge(dim_silv, on=["MG", "ESPACAMENTO"], how="left")
        .merge(dim_fuste, on=["Cova", "Fuste", "Fila", "Codigos"], how="left")
    )[
        [
            "SK_Tempo",
            "SK_Idade",
            "SK_Localizacao",
            "SK_Silvicultura",
            "SK_Fuste",
            "DAP",
            "AltObs",
            "Volume_m3",
        ]
    ]

    # Fato_Clima (usa a linha âncora de projeto em Dim_Localizacao)
    dim_tempo_cli = dim_tempo[dim_tempo["Ano_IFC"].isna()][["SK_Tempo", "Data_Medicao"]]
    fato_clima = (
        df_clima.merge(dim_tempo_cli, on="Data_Medicao", how="inner")
        .merge(dim_loc_proj, on="PROJETO", how="inner")
    )[["SK_Tempo", "SK_Localizacao", "pr", "ET", "RH", "u2", "Rs", "Tmax", "Tmin"]]

    tabelas = [
        ("Dim_Tempo", dim_tempo),
        ("Dim_Idade", dim_idade),
        ("Dim_Localizacao", dim_loc),
        ("Dim_Silvicultura", dim_silv),
        ("Dim_Fuste", dim_fuste),
        ("Fato_Inventario_Fuste", fato_inv),
        ("Fato_Clima", fato_clima),
    ]

    if df_parcelas is not None and not df_parcelas.empty:
        fato_parcela = (
            df_parcelas.merge(
                dim_tempo,
                left_on=["Data_Medicao", "ANO_IFC", "Ano", "Mes"],
                right_on=["Data_Medicao", "Ano_IFC", "Ano", "Mes"],
                how="left",
            )
            .merge(dim_idade, on=["IDADE", "Idade_Anos", "Fase_Desenvolvimento", "ROT", "CICLO"], how="left")
            .merge(dim_loc_inv, on=["PROJETO", "COD_TALHAO", "TALHAO", "Parcela"], how="left")
            .merge(dim_silv, on=["MG", "ESPACAMENTO"], how="left")
        )[
            [
                "SK_Tempo",
                "SK_Idade",
                "SK_Localizacao",
                "SK_Silvicultura",
                "n_fustes_total",
                "n_fustes_vivos",
                "n_covas",
                "n_normal",
                "n_falha",
                "n_morta",
                "n_dominante",
                "n_bifurcada",
                "n_quebrada",
                "sobrevivencia_cova_pct",
                "dap_medio",
                "dap_std",
                "alt_media",
                "hd",
                "ba",
                "nha",
                "vol_parcela_medido",
                "vol_parcela",
                "volumeha",
                "ima",
            ]
        ].rename(
            columns={
                "ba": "ba_ha",
                "vol_parcela_medido": "vol_medido_m3",
                "vol_parcela": "vol_expandido_m3",
            }
        )
        tabelas.append(("Fato_Inventario_Parcela", fato_parcela))

    if df_crescimento is not None and not df_crescimento.empty:
        fato_cresc = (
            df_crescimento.merge(
                dim_tempo.rename(columns={"SK_Tempo": "SK_Tempo_1"}),
                left_on=["Data_Medicao_1", "ANO_IFC_1", "Ano_1", "Mes_1"],
                right_on=["Data_Medicao", "Ano_IFC", "Ano", "Mes"],
                how="left",
            )
            .merge(
                dim_tempo.rename(columns={"SK_Tempo": "SK_Tempo_2"}),
                left_on=["Data_Medicao_2", "ANO_IFC_2", "Ano_2", "Mes_2"],
                right_on=["Data_Medicao", "Ano_IFC", "Ano", "Mes"],
                how="left",
                suffixes=("", "_t2"),
            )
            .merge(
                dim_idade.rename(columns={"SK_Idade": "SK_Idade_1"}),
                left_on=["IDADE_1", "Idade_Anos_1", "Fase_Desenvolvimento_1", "ROT", "CICLO"],
                right_on=["IDADE", "Idade_Anos", "Fase_Desenvolvimento", "ROT", "CICLO"],
                how="left",
            )
            .merge(
                dim_idade.rename(columns={"SK_Idade": "SK_Idade_2"}),
                left_on=["IDADE_2", "Idade_Anos_2", "Fase_Desenvolvimento_2", "ROT", "CICLO_2"],
                right_on=["IDADE", "Idade_Anos", "Fase_Desenvolvimento", "ROT", "CICLO"],
                how="left",
                suffixes=("", "_i2"),
            )
            .merge(dim_loc_inv, on=["PROJETO", "COD_TALHAO", "TALHAO", "Parcela"], how="left")
            .merge(dim_silv, on=["MG", "ESPACAMENTO"], how="left")
        )[
            [
                "SK_Tempo_1",
                "SK_Tempo_2",
                "SK_Idade_1",
                "SK_Idade_2",
                "SK_Localizacao",
                "SK_Silvicultura",
                "idade1",
                "idade2",
                "dt_meses",
                "volumeha1",
                "volumeha2",
                "ba1",
                "nha1",
                "ima1",
                "ima2",
                "ica",
                "sobrevivencia_pct",
                "pr_acum",
                "et_acum",
                "balanco_hidrico",
                "indice_umidade",
                "tmed_media",
                "tmax_media",
                "tmin_media",
                "vpd_media",
            ]
        ]
        tabelas.append(("Fato_Crescimento_Parcela", fato_cresc))

    for nome_tabela, df_carga in tabelas:
        con.register("tmp_df", df_carga)
        con.execute(f"INSERT INTO {nome_tabela} SELECT * FROM tmp_df")
        con.unregister("tmp_df")

    contagens = {
        t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t, _ in tabelas
    }
    con.close()
    return contagens


def main() -> None:
    raiz = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Etapa Load: popula Data Warehouse DuckDB.")
    parser.add_argument(
        "--staging-dir", type=Path, default=raiz / "dados" / "processados" / "staging"
    )
    parser.add_argument("--schema-sql", type=Path, default=raiz / "dw" / "schema.sql")
    parser.add_argument("--db-path", type=Path, default=raiz / "dw" / "bi_florestal.duckdb")
    args = parser.parse_args()

    df_inv = pd.read_pickle(args.staging_dir / "ifc_tratado.pkl")
    df_clima = pd.read_pickle(args.staging_dir / "clima_tratado.pkl")
    parc_path = args.staging_dir / "parcelas_tratadas.pkl"
    cresc_path = args.staging_dir / "pares_crescimento.pkl"
    df_parcelas = pd.read_pickle(parc_path) if parc_path.exists() else None
    df_crescimento = pd.read_pickle(cresc_path) if cresc_path.exists() else None

    print("[Load] Construindo e populando Data Warehouse DuckDB...")
    contagens_dw = construir_e_carregar_dw(
        df_inv,
        df_clima,
        args.schema_sql,
        args.db_path,
        df_parcelas=df_parcelas,
        df_crescimento=df_crescimento,
    )
    resumo_tabelas = ", ".join(f"{k}: {v:,}" for k, v in contagens_dw.items())
    print(f"[Load] Concluído! DW salvo em {args.db_path} ({resumo_tabelas})")


if __name__ == "__main__":
    main()
