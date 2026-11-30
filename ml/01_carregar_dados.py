"""Etapa 1A — Carregamento imutável do dataset tratado com hash de auditoria."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from ml.config import DATA_PATH, OUT_DIR, SCHEMA, carregar_bundle


def main() -> None:
    bundle = carregar_bundle()

    print(f"Dataset carregado: {bundle.n_rows:,} linhas x {bundle.n_cols} colunas")
    print(f"Alvo: {SCHEMA.target_col} | Tarefa: {SCHEMA.task_type.value} | Grupo: {SCHEMA.group_col}")
    print(f"Colunas ignoradas (anti-leakage/IDs): {', '.join(SCHEMA.ignore_cols)}")
    print(f"Hash SHA-256 do dataset: {bundle.dataset_hash}")

    manifesto = {
        "data_path": str(DATA_PATH),
        "dataset_hash": bundle.dataset_hash,
        "n_rows": bundle.n_rows,
        "n_cols": bundle.n_cols,
        "target_col": SCHEMA.target_col,
        "task_type": SCHEMA.task_type.value,
        "group_col": SCHEMA.group_col,
        "ignore_cols": list(SCHEMA.ignore_cols),
    }
    destino = OUT_DIR / "stage1a_load_manifest.json"
    destino.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Manifesto de carregamento salvo em: {destino}")


if __name__ == "__main__":
    main()
