"""Resumo em linguagem simples e legenda de níveis no front-end.

O resumo é puro, roda sem DOM e é exercitado pelo Node, então o teste
cobre o comportamento real e não apenas a presença de strings no arquivo.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "frontend" / "app.js"

SCRIPT = """
require('./frontend/app.js');
let bruto = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', parte => { bruto += parte; });
process.stdin.on('end', () => {
  const entrada = JSON.parse(bruto);
  const saida = globalThis.__VTS_TEST__.resumoSimples(entrada.brief, entrada.lang);
  process.stdout.write(JSON.stringify(saida));
});
"""


def _node():
    executavel = shutil.which("node")
    if not executavel:
        pytest.skip("Node não está disponível")
    return executavel


def resumo(brief, lang="pt"):
    entrada = json.dumps({"brief": brief, "lang": lang}, ensure_ascii=False)
    resultado = subprocess.run(
        [_node(), "-e", SCRIPT],
        input=entrada,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=RAIZ,
        timeout=30,
        check=True,
    )
    return json.loads(resultado.stdout)


def brief(**mudancas):
    base = {
        "variant": {
            "gene": "BRAF",
            "change": {"short": "V600E"},
            "rsid": "rs113488022",
            "clinvar": {"significance": ["Pathogenic"]},
        },
        "trials": {
            "items": [
                {"tier": "variant", "status": "RECRUITING"},
                {"tier": "codon", "status": "NOT_YET_RECRUITING"},
                {"tier": "gene", "status": "RECRUITING"},
            ]
        },
    }
    base.update(mudancas)
    return base


def test_resumo_em_portugues_traduz_clinvar_e_conta_ensaios():
    linhas = resumo(brief())
    assert len(linhas) == 2
    assert "BRAF V600E" in linhas[0]
    assert "patogênica" in linhas[0]
    assert "1" in linhas[1] and "2" in linhas[1]
    assert "recrutando agora" in linhas[1]


def test_resumo_sem_registro_no_clinvar_evita_falsa_seguranca():
    variante = brief()["variant"]
    variante["clinvar"] = {"significance": []}
    linhas = resumo(brief(variant=variante))
    assert "Não há registro de BRAF V600E no ClinVar" in linhas[0]
    assert "não significa" in linhas[0]


def test_resumo_sem_ensaios_usa_frase_propria():
    linhas = resumo(brief(trials={"items": []}))
    assert "Nenhum ensaio" in linhas[1]


def test_resumo_em_ingles_acompanha_o_idioma():
    linhas = resumo(brief(), lang="en")
    assert "ClinVar classifies this change as pathogenic" in linhas[0]
    assert "Recruiting now: 1" in linhas[1]


def test_interpretacoes_do_clinvar_sao_reconhecidas():
    casos = {
        "Likely pathogenic": "provavelmente patogênica",
        "Pathogenic/Likely pathogenic": "patogênica ou provavelmente patogênica",
        "Uncertain significance": "significado incerto",
        "Conflicting interpretations of pathogenicity": "conflitantes",
        "Likely benign": "provavelmente benigna",
        "Benign": "benigna",
        "risk factor": "fator de risco",
        "drug response": "medicamento",
    }
    for significado, trecho in casos.items():
        variante = brief()["variant"]
        variante["clinvar"] = {"significance": [significado]}
        linhas = resumo(brief(variant=variante))
        assert trecho in linhas[0].lower(), significado


def test_resumo_e_legenda_estao_ligados_na_interface():
    js = APP.read_text(encoding="utf-8")
    for trecho in (
        "function resumoSimples",
        "function summaryCard",
        "function legendCard",
        "plain_title",
        "legend_title",
        "legend_all_d",
        "t1_d",
        "summaryCard(d)",
        "legendCard()",
    ):
        assert trecho in js, trecho
