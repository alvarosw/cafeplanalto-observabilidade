#!/usr/bin/env python3
"""Gera validacao/<etapa>/report.md a partir de validacao/<etapa>/report.json.

Uso: python3 validacao/gerar_report.py etapa1
"""
import json
import sys
from collections import Counter
from pathlib import Path

ICONE = {"PASSOU": "✅", "FALHOU": "❌", "PARCIAL": "⚠️"}


def main() -> None:
    etapa = sys.argv[1]
    base = Path(__file__).resolve().parent / etapa
    testes = json.loads((base / "report.json").read_text(encoding="utf-8"))
    cont = Counter(t["resultado"] for t in testes)
    meta_path = base / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    linhas = [f"# Validação independente — {etapa}", ""]
    if meta.get("descricao"):
        linhas += [meta["descricao"], ""]
    linhas += [
        f"Resultado: **{cont.get('PASSOU', 0)} PASSOU · {cont.get('PARCIAL', 0)} PARCIAL · "
        f"{cont.get('FALHOU', 0)} FALHOU** ({len(testes)} testes).",
        "",
        "Dados estruturados em `report.json`; saídas brutas em `evidencias/`.",
        "",
        "| ID | Requisito | Descrição | Resultado | Evidência |",
        "|---|---|---|---|---|",
    ]
    for t in testes:
        ev = t.get("evidencia", "")
        linhas.append(
            f"| {t['id']} | {t['requisito']} | {t['descricao']} | "
            f"{ICONE.get(t['resultado'], '')} {t['resultado']} | [{ev}]({ev}) |"
        )
    linhas += ["", "## Detalhes", ""]
    for t in testes:
        linhas += [
            f"### {t['id']} — {t['descricao']} ({t['resultado']})",
            "",
            f"- **Requisito:** {t['requisito']}",
            f"- **Esperado:** {t['esperado']}",
            f"- **Obtido:** {t['obtido']}",
            f"- **Quando:** {t.get('timestamp', '')}",
            "",
            "Entrada:",
            "",
            "```bash",
            t["entrada"],
            "```",
            "",
        ]
    for chave, titulo in (("observacoes", "Observações"), ("revisao", "Revisão do orquestrador")):
        if meta.get(chave):
            linhas += [f"## {titulo}", ""] + [f"- {o}" for o in meta[chave]] + [""]
    (base / "report.md").write_text("\n".join(linhas), encoding="utf-8")
    print(f"{base / 'report.md'}: {dict(cont)}")


if __name__ == "__main__":
    main()
