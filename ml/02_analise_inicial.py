"""Etapa 1B — Análise inicial dos dados originais (perfilamento, achados e distribuições)."""

from __future__ import annotations

import csv
import html
import sys
from pathlib import Path

import numpy as np

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

import experimental_ml.features.visualization as _viz
from experimental_ml.data import ColumnProfile, DatasetBundle, DatasetProfile, profile_dataset

from ml.config import FIG_DIR, OUT_DIR, carregar_bundle


def _render_svg_histogram(col_name: str, values: np.ndarray, col_prof: ColumnProfile) -> str:
    """Gera histograma SVG leve para distribuição univariada de variável numérica."""
    valid = values[~np.isnan(values)] if np.issubdtype(values.dtype, np.floating) else values
    counts, edges = np.histogram(valid, bins=20)
    max_c = int(counts.max()) if len(counts) and counts.max() > 0 else 1
    w, h, pad_l, pad_r, pad_t, pad_b = 560, 240, 48, 20, 36, 40
    plot_w, plot_h = w - pad_l - pad_r, h - pad_t - pad_b
    bar_w = plot_w / len(counts)

    bars = []
    for i, c in enumerate(counts):
        bh = (int(c) / max_c) * plot_h
        x = pad_l + i * bar_w
        y = pad_t + plot_h - bh
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(bar_w - 2, 1):.1f}" '
            f'height="{bh:.1f}" fill="#34d399" rx="2"/>'
        )

    ns = col_prof.numeric_stats
    sub = f"n={len(valid)} | média={ns.mean:.2f} | med={ns.median:.2f} | dp={ns.std:.2f}" if ns else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'style="background:#0f1914;font-family:sans-serif">\n'
        f'  <text x="{pad_l}" y="20" fill="#eef5f0" font-size="13" font-weight="700">'
        f'{html.escape(col_name)} ({html.escape(str(col_prof.role))})</text>\n'
        f'  <text x="{w - pad_r}" y="20" text-anchor="end" fill="#9eb7aa" font-size="11">'
        f'{html.escape(sub)}</text>\n'
        f'  <line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" stroke="#274437"/>\n'
        + "\n".join(bars)
        + f'\n  <text x="{pad_l}" y="{h - 12}" fill="#9eb7aa" font-size="11">{edges[0]:.2f}</text>\n'
        f'  <text x="{w - pad_r}" y="{h - 12}" text-anchor="end" fill="#9eb7aa" font-size="11">{edges[-1]:.2f}</text>\n'
        f"</svg>"
    )


def _render_svg_bars(col_name: str, col_prof: ColumnProfile) -> str:
    """Gera gráfico de barras SVG para top categorias de variável categórica."""
    cs = col_prof.categorical_stats
    freqs = list(cs.frequencies[:10]) if cs else []
    max_c = max((f.count for f in freqs), default=1)
    w, pad_l, pad_r, pad_t, row_h = 560, 170, 60, 36, 22
    h = pad_t + max(len(freqs), 1) * row_h + 18
    plot_w = w - pad_l - pad_r

    rows = []
    for idx, f in enumerate(freqs):
        y = pad_t + idx * row_h
        bw = (f.count / max_c) * plot_w
        label = html.escape(str(f.value)[:22])
        rows.append(
            f'<text x="{pad_l - 8}" y="{y + 13}" text-anchor="end" fill="#eef5f0" font-size="11">{label}</text>'
            f'<rect x="{pad_l}" y="{y + 2}" width="{bw:.1f}" height="15" fill="#38bdf8" rx="2"/>'
            f'<text x="{pad_l + bw + 6:.1f}" y="{y + 13}" fill="#9eb7aa" font-size="11">{f.count}</text>'
        )

    sub = f"cardinalidade={cs.cardinality}" if cs else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'style="background:#0f1914;font-family:sans-serif">\n'
        f'  <text x="16" y="20" fill="#eef5f0" font-size="13" font-weight="700">'
        f'{html.escape(col_name)} ({html.escape(str(col_prof.role))})</text>\n'
        f'  <text x="{w - 16}" y="20" text-anchor="end" fill="#9eb7aa" font-size="11">{sub}</text>\n'
        + "\n".join(rows)
        + "\n</svg>"
    )


def _salvar_relatorio_perfil(
    bundle: DatasetBundle,
    profile: DatasetProfile,
    figure_entries: list[tuple[str, str, object]],
) -> None:
    """Exporta resumo tabular em CSV e relatório Markdown da Etapa 1B."""
    csv_path = OUT_DIR / "dataset_profile_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "coluna",
                "role",
                "semantic_type",
                "n_missing",
                "n_unique",
                "mean",
                "std",
                "min",
                "q1",
                "median",
                "q3",
                "max",
            ]
        )
        for name, cp in profile.columns.items():
            ns = cp.numeric_stats
            writer.writerow(
                [
                    name,
                    cp.role,
                    cp.semantic_type,
                    cp.n_missing,
                    cp.n_unique,
                    round(ns.mean, 4) if ns else "",
                    round(ns.std, 4) if ns else "",
                    round(ns.min, 4) if ns else "",
                    round(ns.q1, 4) if ns else "",
                    round(ns.median, 4) if ns else "",
                    round(ns.q3, 4) if ns else "",
                    round(ns.max, 4) if ns else "",
                ]
            )

    if hasattr(_viz, "render_stage1_profile_report"):
        md_text = _viz.render_stage1_profile_report(
            profile, figure_entries=figure_entries, fmt="markdown"
        )
    else:
        linhas_find = "\n".join(
            f"- **[{fd.severity}] `{fd.code}`:** {fd.message}" for fd in profile.findings
        )
        linhas_stats = "\n".join(
            f"| `{name}` | `{cp.role}` | {cp.n_missing} | {cp.n_unique} | "
            f"{f'{cp.numeric_stats.mean:.2f}' if cp.numeric_stats else '-'} | "
            f"{f'{cp.numeric_stats.std:.2f}' if cp.numeric_stats else '-'} | "
            f"{f'{cp.numeric_stats.median:.2f}' if cp.numeric_stats else '-'} | "
            f"{f'{cp.numeric_stats.iqr:.2f}' if cp.numeric_stats else '-'} |"
            for name, cp in profile.columns.items()
        )
        md_text = (
            f"# Perfilamento Inicial do Dataset (Etapa 1B)\n\n"
            f"- **Linhas:** {profile.n_rows:,} | **Colunas:** {profile.n_cols}\n"
            f"- **Duplicatas:** {profile.duplicate_rows}\n"
            f"- **Hash SHA-256:** `{bundle.dataset_hash}`\n\n"
            f"## Achados Diagnósticos ({len(profile.findings)})\n\n{linhas_find}\n\n"
            f"## Distribuição das Variáveis\n\n"
            f"| Coluna | Papel | Nulos | Únicos | Média | Desvio Padrão | Mediana | IQR |\n"
            f"|---|---|---:|---:|---:|---:|---:|---:|\n{linhas_stats}\n"
        )
    (OUT_DIR / "dataset_profile.md").write_text(md_text, encoding="utf-8")


def main() -> None:
    bundle = carregar_bundle()
    profile = profile_dataset(bundle)

    print(f"Perfilamento concluído: {profile.n_rows:,} linhas x {profile.n_cols} colunas")
    print(f"Achados diagnósticos encontrados: {len(profile.findings)}")
    for finding in profile.findings:
        print(f"  - [{finding.severity}] {finding.code}: {finding.message}")

    use_pkg_chart = hasattr(_viz, "render_univariate_profile_chart")
    figure_entries: list[tuple[str, str, object]] = []
    for col_name, col_prof in profile.columns.items():
        if use_pkg_chart:
            png_bytes = _viz.render_univariate_profile_chart(col_prof, bundle.columns[col_name])
            fig_path = FIG_DIR / f"profile_{col_name}.png"
            fig_path.write_bytes(png_bytes)
            figure_entries.append((col_name, f"figures/profile_{col_name}.png", col_prof.semantic_type))
        else:
            svg = (
                _render_svg_histogram(col_name, np.asarray(bundle.columns[col_name], dtype=float), col_prof)
                if col_prof.numeric_stats is not None
                else _render_svg_bars(col_name, col_prof)
            )
            fig_path = FIG_DIR / f"profile_{col_name}.svg"
            fig_path.write_text(svg, encoding="utf-8")
            figure_entries.append((col_name, f"figures/profile_{col_name}.svg", col_prof.semantic_type))

    _salvar_relatorio_perfil(bundle, profile, figure_entries)
    print(f"Gráficos de distribuição ({len(figure_entries)}) e relatório salvos em: {OUT_DIR}")


if __name__ == "__main__":
    main()
