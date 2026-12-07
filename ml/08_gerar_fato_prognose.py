"""Etapa ML -> BI: grava predições OOF históricas e projeções futuras (+12m) em Fato_Prognose."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from experimental_ml.features import load_scenarios
from experimental_ml.models import load_models_catalog
from experimental_ml.orchestration import load_oof_predictions

from ml.config import DATA_PATH, EXP_DIR, OUT_DIR


def _pressao_saturacao_tetens(temp_c: float) -> float:
    return float(0.6108 * np.exp((17.27 * temp_c) / (temp_c + 237.3)))


def _classificar_colheita(idade_alvo: float, ica_prev: float, ima_prev: float) -> str:
    """Classifica prioridade de colheita pela relação biológica ICA x IMA e idade."""
    if ica_prev < ima_prev and idade_alvo >= 60.0:
        return "Corte Prioritário (ICA < IMA)"
    if ica_prev <= ima_prev * 1.15 and idade_alvo >= 48.0:
        return "Janela de Maturação (ICA ≈ IMA)"
    return "Manter em Crescimento (ICA > IMA)"


def _resumo_climatico_cenario(df_cli_proj: pd.DataFrame, tipo: str) -> dict[str, float]:
    """Deriva um ano climático representativo por projeto (NORMAL, SECA_P10, CHUVOSO_P90)."""
    anuais = (
        df_cli_proj.groupby("Ano", as_index=False)
        .agg(
            pr=("pr", "sum"),
            ET=("ET", "sum"),
            RH=("RH", "mean"),
            u2=("u2", "mean"),
            Rs=("Rs", "mean"),
            Tmax=("Tmax", "mean"),
            Tmin=("Tmin", "mean"),
        )
        .sort_values("pr")
        .reset_index(drop=True)
    )
    if anuais.empty:
        return {
            k: 0.0
            for k in (
                "pr",
                "ET",
                "RH",
                "u2",
                "Rs",
                "Tmax",
                "Tmin",
                "balanco_hidrico",
                "indice_umidade",
                "tmed",
                "dtr",
                "vpd",
                "razao_agua_radiacao",
            )
        }

    if tipo == "SECA_P10":
        q = 0.10
        row = anuais.quantile(q, numeric_only=True)
        # Em seca: chuva baixa (P10), mas ET/Tmax/Rs altos (P90) e RH baixo (P10)
        pr = float(anuais["pr"].quantile(0.10))
        et = float(anuais["ET"].quantile(0.90))
        rh = float(anuais["RH"].quantile(0.10))
        tmax = float(anuais["Tmax"].quantile(0.90))
        tmin = float(anuais["Tmin"].quantile(0.50))
        rs = float(anuais["Rs"].quantile(0.90))
        u2 = float(anuais["u2"].quantile(0.50))
        _ = row
    elif tipo == "CHUVOSO_P90":
        pr = float(anuais["pr"].quantile(0.90))
        et = float(anuais["ET"].quantile(0.10))
        rh = float(anuais["RH"].quantile(0.90))
        tmax = float(anuais["Tmax"].quantile(0.10))
        tmin = float(anuais["Tmin"].quantile(0.50))
        rs = float(anuais["Rs"].quantile(0.10))
        u2 = float(anuais["u2"].quantile(0.50))
    else:  # NORMAL
        pr = float(anuais["pr"].median())
        et = float(anuais["ET"].median())
        rh = float(anuais["RH"].median())
        tmax = float(anuais["Tmax"].median())
        tmin = float(anuais["Tmin"].median())
        rs = float(anuais["Rs"].median())
        u2 = float(anuais["u2"].median())

    tmed = (tmax + tmin) / 2.0
    dtr = tmax - tmin
    es_med = (_pressao_saturacao_tetens(tmax) + _pressao_saturacao_tetens(tmin)) / 2.0
    vpd = es_med * (1.0 - (rh / 100.0))
    return {
        "pr": pr,
        "ET": et,
        "RH": rh,
        "u2": u2,
        "Rs": rs,
        "Tmax": tmax,
        "Tmin": tmin,
        "balanco_hidrico": pr - et,
        "indice_umidade": pr / et if et > 0 else 1.0,
        "tmed": tmed,
        "dtr": dtr,
        "vpd": vpd,
        "razao_agua_radiacao": pr / rs if rs > 0 else 0.0,
    }


def _resolver_features_cenario(
    scenario_id: str, scenarios_path: Path, df_ml: pd.DataFrame
) -> list[str]:
    cat = load_scenarios(scenarios_path)
    for sc in cat.scenarios:
        if sc.scenario_id == scenario_id:
            if sc.selected_features:
                return list(sc.selected_features)
    # Fallback se cenário dinâmico: usa todas as features candidatas
    ignoradas = {"COD_TALHAO", "Parcela", "grupo_parcela", "TALHAO", "volumeha2", "ln_volumeha2", "ima2", "ica", "sobrevivencia_pct"}
    return [c for c in df_ml.columns if c not in ignoradas]


def main() -> None:
    parser = argparse.ArgumentParser(description="Popula Fato_Prognose no DuckDB a partir do modelo campeão.")
    parser.add_argument("--db-path", type=Path, default=_RAIZ / "dw" / "bi_florestal.duckdb")
    args = parser.parse_args()

    champ_path = OUT_DIR / "modelo_campeao.json"
    if not champ_path.exists():
        raise FileNotFoundError(f"{champ_path} não encontrado. Execute ml/07_analise_estatistica_campeao.py antes.")
    champ_info = json.loads(champ_path.read_text(encoding="utf-8"))
    model_id = str(champ_info["model_id"])
    scenario_id = str(champ_info["scenario_id"])

    df_ml = pd.read_csv(DATA_PATH)
    features = _resolver_features_cenario(
        scenario_id, EXP_DIR / "configuration" / "scenarios.json", df_ml
    )

    # 1. Bloco OOF Histórico (3.262 pares)
    oof = load_oof_predictions(model_id, scenario_id, EXP_DIR / "runs")
    obs_idx = [int(str(oid).replace("obs_", "")) for oid in oof.observation_ids]
    df_oof_ref = df_ml.iloc[obs_idx].copy().reset_index(drop=True)
    df_oof_ref["volumeha_previsto"] = np.maximum(0.0, np.asarray(oof.y_pred, dtype=float))

    con = duckdb.connect(str(args.db_path))

    # Mapeamento das chaves SK_* do DW para os 3.262 pares de crescimento
    dw_pares = con.execute(
        """
        SELECT
            l.PROJETO,
            l.TALHAO,
            l.Parcela,
            c.SK_Tempo_1 AS SK_Tempo_Ref,
            c.SK_Idade_1 AS SK_Idade_Ref,
            c.SK_Localizacao,
            c.SK_Silvicultura,
            c.idade1,
            c.idade2
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        """
    ).fetchdf()

    df_oof_merged = df_oof_ref.merge(
        dw_pares,
        on=["PROJETO", "TALHAO", "Parcela", "idade1", "idade2"],
        how="inner",
    )
    if len(df_oof_merged) != len(df_oof_ref):
        raise RuntimeError(
            f"Divergência no mapeamento OOF -> DW: {len(df_oof_merged)} vs {len(df_oof_ref)}"
        )

    registros_prog: list[dict[str, object]] = []
    for _, r in df_oof_merged.iterrows():
        v_atual = float(r["volumeha1"])
        v_real = float(r["volumeha2"])
        v_prev = float(r["volumeha_previsto"])
        erro = v_prev - v_real
        erro_pct = (erro / v_real) * 100.0 if v_real > 0 else np.nan
        idade_alvo = float(r["idade2"])
        dt_m = float(r["dt_meses"])
        ima_prev = v_prev / (idade_alvo / 12.0) if idade_alvo > 0 else np.nan
        ica_prev = (v_prev - v_atual) / (dt_m / 12.0) if dt_m > 0 else np.nan
        registros_prog.append(
            {
                "SK_Cenario_Prognose": 1,
                "SK_Tempo_Ref": int(r["SK_Tempo_Ref"]),
                "SK_Idade_Ref": int(r["SK_Idade_Ref"]),
                "SK_Localizacao": int(r["SK_Localizacao"]),
                "SK_Silvicultura": int(r["SK_Silvicultura"]),
                "idade_ref": round(float(r["idade1"]), 2),
                "idade_alvo": round(idade_alvo, 2),
                "volumeha_atual": round(v_atual, 2),
                "volumeha_real": round(v_real, 2),
                "volumeha_previsto": round(v_prev, 2),
                "erro_m3ha": round(erro, 2),
                "erro_pct": round(erro_pct, 2) if pd.notna(erro_pct) else np.nan,
                "ima_previsto": round(ima_prev, 2),
                "ica_previsto": round(ica_prev, 2),
                "prioridade_colheita": _classificar_colheita(idade_alvo, ica_prev, ima_prev),
            }
        )

    # 2. Retreino do modelo campeão na base completa + Importância por Permutação
    models_cat = load_models_catalog(EXP_DIR / "configuration" / "models.json")
    spec_camp = next(m for m in models_cat.models if m.model_id == model_id)
    modelo_full = spec_camp.estimator_factory(42)

    X_full = df_ml[features].to_numpy(dtype=object)
    y_full = df_ml["volumeha2"].to_numpy(dtype=float)
    modelo_full.fit(X_full, y_full)

    perm = permutation_importance(
        modelo_full, X_full, y_full, n_repeats=5, random_state=42, scoring="neg_root_mean_squared_error"
    )
    imp_df = (
        pd.DataFrame(
            {
                "feature": features,
                "importance_mean": perm.importances_mean,
                "importance_std": perm.importances_std,
            }
        )
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )
    imp_df.to_csv(OUT_DIR / "importancia_variaveis_campeao.csv", index=False)

    # 3. Bloco Projeção Futura (+12 meses) para última medição válida de cada parcela ativa
    ultimas_parcelas = con.execute(
        """
        WITH ranked AS (
            SELECT
                p.SK_Tempo,
                p.SK_Idade,
                p.SK_Localizacao,
                p.SK_Silvicultura,
                t.Data_Medicao,
                t.Ano,
                i.IDADE,
                i.ROT,
                i.CICLO,
                l.PROJETO,
                l.Parcela,
                s.MG,
                s.ESPACAMENTO,
                p.dap_medio,
                p.dap_std,
                p.alt_media,
                p.hd,
                p.ba_ha,
                p.nha,
                p.volumeha,
                p.ima,
                ROW_NUMBER() OVER (PARTITION BY p.SK_Localizacao ORDER BY t.Data_Medicao DESC) AS rn
            FROM Fato_Inventario_Parcela p
            JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
            JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
            JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
            JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
            WHERE p.volumeha IS NOT NULL AND p.volumeha > 0
        )
        SELECT * FROM ranked WHERE rn = 1
        """
    ).fetchdf()

    # Estatísticas min/max de DAP e AltObs por parcela na data de referência
    extremos_fuste = con.execute(
        """
        SELECT
            f.SK_Tempo,
            f.SK_Localizacao,
            MIN(CASE WHEN f.DAP > 0 THEN f.DAP END) AS dap_min1,
            MAX(CASE WHEN f.DAP > 0 THEN f.DAP END) AS dap_max1,
            MIN(CASE WHEN f.AltObs > 0 THEN f.AltObs END) AS ht_min1,
            MAX(CASE WHEN f.AltObs > 0 THEN f.AltObs END) AS ht_max1
        FROM Fato_Inventario_Fuste f
        GROUP BY f.SK_Tempo, f.SK_Localizacao
        """
    ).fetchdf()

    ultimas_parcelas = ultimas_parcelas.merge(
        extremos_fuste, on=["SK_Tempo", "SK_Localizacao"], how="left"
    )

    clima_dw = con.execute(
        """
        SELECT
            l.PROJETO,
            t.Ano,
            t.Mes,
            c.pr, c.ET, c.RH, c.u2, c.Rs, c.Tmax, c.Tmin
        FROM Fato_Clima c
        JOIN Dim_Tempo t ON c.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        """
    ).fetchdf()

    cenarios_futuros = [
        (2, "NORMAL"),
        (3, "SECA_P10"),
        (4, "CHUVOSO_P90"),
    ]
    clima_cache: dict[tuple[str, str], dict[str, float]] = {}
    for proj, grp in clima_dw.groupby("PROJETO"):
        for _, nome_cen in cenarios_futuros:
            clima_cache[(str(proj), nome_cen)] = _resumo_climatico_cenario(grp, nome_cen)

    # Médias globais de fallback para alt_media/ht_min/ht_max caso ausentes
    alt_med_global = float(df_ml["alt_media1"].median())
    ht_min_global = float(df_ml["ht_min1"].median())
    ht_max_global = float(df_ml["ht_max1"].median())

    for sk_cen, nome_cen in cenarios_futuros:
        linhas_feat: list[dict[str, object]] = []
        for _, p in ultimas_parcelas.iterrows():
            proj = str(p["PROJETO"])
            cli_cen = clima_cache.get((proj, nome_cen)) or next(iter(clima_cache.values()))
            idade1 = float(p["IDADE"])
            idade2 = idade1 + 12.0
            ano1 = int(p["Ano"])
            ano2 = ano1 + 1
            alt_m = float(p["alt_media"]) if pd.notna(p["alt_media"]) else alt_med_global
            hd_v = float(p["hd"]) if pd.notna(p["hd"]) else alt_m
            ht_min_v = float(p["ht_min1"]) if pd.notna(p["ht_min1"]) else ht_min_global
            ht_max_v = float(p["ht_max1"]) if pd.notna(p["ht_max1"]) else ht_max_global
            dap_m = float(p["dap_medio"])
            dap_min_v = float(p["dap_min1"]) if pd.notna(p["dap_min1"]) else dap_m * 0.6
            dap_max_v = float(p["dap_max1"]) if pd.notna(p["dap_max1"]) else dap_m * 1.3
            ba_v = float(p["ba_ha"])
            vol_v = float(p["volumeha"])

            ciclo_raw = int(p["CICLO"]) if pd.notna(p["CICLO"]) else 1
            ciclo_val = ciclo_raw if 1 <= ciclo_raw <= 5 else 1
            feat_row: dict[str, object] = {
                "PROJETO": proj,
                "ROT": int(p["ROT"]) if pd.notna(p["ROT"]) else 1,
                "CICLO": ciclo_val,
                "MG": str(p["MG"]),
                "ESPACAMENTO": str(p["ESPACAMENTO"]),
                "ano1": ano1,
                "ano2": ano2,
                "idade1": idade1,
                "idade2": idade2,
                "dt_meses": 12.0,
                "invid2": 1.0 / idade2,
                "razao_idade": idade1 / idade2,
                "dap_medio1": dap_m,
                "dap_std1": float(p["dap_std"]),
                "dap_min1": dap_min_v,
                "dap_max1": dap_max_v,
                "alt_media1": alt_m,
                "ht_min1": ht_min_v,
                "ht_max1": ht_max_v,
                "hd1": hd_v,
                "ba1": ba_v,
                "ln_ba1": float(np.log(ba_v)) if ba_v > 0 else 0.0,
                "nha1": float(p["nha"]),
                "volumeha1": vol_v,
                "ln_volumeha1": float(np.log(vol_v)) if vol_v > 0 else 0.0,
                "ima1": float(p["ima"]) if pd.notna(p["ima"]) else (vol_v / (idade1 / 12.0)),
                "pr_acum": cli_cen["pr"],
                "et_acum": cli_cen["ET"],
                "balanco_hidrico": cli_cen["balanco_hidrico"],
                "indice_umidade": cli_cen["indice_umidade"],
                "tmax_media": cli_cen["Tmax"],
                "tmin_media": cli_cen["Tmin"],
                "tmed_media": cli_cen["tmed"],
                "dtr_media": cli_cen["dtr"],
                "rh_media": cli_cen["RH"],
                "vpd_media": cli_cen["vpd"],
                "rs_media": cli_cen["Rs"],
                "u2_media": cli_cen["u2"],
                "razao_agua_radiacao": cli_cen["razao_agua_radiacao"],
            }
            for var in (
                "pr",
                "ET",
                "RH",
                "u2",
                "Rs",
                "Tmax",
                "Tmin",
                "balanco_hidrico",
                "indice_umidade",
                "tmed",
                "dtr",
                "vpd",
                "razao_agua_radiacao",
            ):
                val = cli_cen[var]
                feat_row[f"{var}_1"] = val
                feat_row[f"{var}_2"] = val
                feat_row[f"delta_{var}"] = 0.0
                feat_row[f"media_{var}"] = val

            linhas_feat.append(feat_row)

        df_fut = pd.DataFrame(linhas_feat)
        X_fut = df_fut[features].to_numpy(dtype=object)
        preds_fut = np.maximum(0.0, modelo_full.predict(X_fut))

        for idx, (_, p) in enumerate(ultimas_parcelas.iterrows()):
            v_atual = float(p["volumeha"])
            v_prev = max(v_atual * 0.95, float(preds_fut[idx]))
            idade_ref = float(p["IDADE"])
            idade_alvo = idade_ref + 12.0
            ima_prev = v_prev / (idade_alvo / 12.0)
            ica_prev = v_prev - v_atual  # dt = 12 meses = 1 ano
            registros_prog.append(
                {
                    "SK_Cenario_Prognose": sk_cen,
                    "SK_Tempo_Ref": int(p["SK_Tempo"]),
                    "SK_Idade_Ref": int(p["SK_Idade"]),
                    "SK_Localizacao": int(p["SK_Localizacao"]),
                    "SK_Silvicultura": int(p["SK_Silvicultura"]),
                    "idade_ref": round(idade_ref, 2),
                    "idade_alvo": round(idade_alvo, 2),
                    "volumeha_atual": round(v_atual, 2),
                    "volumeha_real": None,
                    "volumeha_previsto": round(v_prev, 2),
                    "erro_m3ha": None,
                    "erro_pct": None,
                    "ima_previsto": round(ima_prev, 2),
                    "ica_previsto": round(ica_prev, 2),
                    "prioridade_colheita": _classificar_colheita(idade_alvo, ica_prev, ima_prev),
                }
            )

    dim_cenario_df = pd.DataFrame(
        [
            (1, "OOF_HISTORICO", "HISTORICO_REAL", scenario_id, model_id, 12),
            (2, "PROJECAO_FUTURA", "NORMAL", scenario_id, model_id, 12),
            (3, "PROJECAO_FUTURA", "SECA_P10", scenario_id, model_id, 12),
            (4, "PROJECAO_FUTURA", "CHUVOSO_P90", scenario_id, model_id, 12),
        ],
        columns=[
            "SK_Cenario_Prognose",
            "tipo_registro",
            "cenario_clima",
            "scenario_id",
            "model_id",
            "horizonte_meses",
        ],
    )
    fato_prog_df = pd.DataFrame(registros_prog)

    con.execute("DELETE FROM Fato_Prognose")
    con.execute("DELETE FROM Dim_Cenario_Prognose")
    con.register("tmp_dim_cen", dim_cenario_df)
    con.execute("INSERT INTO Dim_Cenario_Prognose SELECT * FROM tmp_dim_cen")
    con.unregister("tmp_dim_cen")

    con.register("tmp_fato_prog", fato_prog_df)
    con.execute("INSERT INTO Fato_Prognose SELECT * FROM tmp_fato_prog")
    con.unregister("tmp_fato_prog")

    resumo_dw = con.execute(
        """
        SELECT
            d.tipo_registro,
            d.cenario_clima,
            COUNT(*) AS registros,
            ROUND(AVG(f.volumeha_atual), 2) AS vol_atual_medio,
            ROUND(AVG(f.volumeha_previsto), 2) AS vol_previsto_medio,
            ROUND(AVG(f.ica_previsto), 2) AS ica_previsto_medio
        FROM Fato_Prognose f
        JOIN Dim_Cenario_Prognose d ON f.SK_Cenario_Prognose = d.SK_Cenario_Prognose
        GROUP BY d.SK_Cenario_Prognose, d.tipo_registro, d.cenario_clima
        ORDER BY d.SK_Cenario_Prognose
        """
    ).fetchdf()
    con.close()

    print("=== Fato_Prognose Carregada no DuckDB ===")
    print(resumo_dw.to_string(index=False))
    print(f"\nTop 10 Features (Permutation Importance — {model_id}):")
    print(imp_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
