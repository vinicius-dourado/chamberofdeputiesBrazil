"""
Execução orçamentária e orçamento autorizado de ações do Poder Executivo, pela API do Portal da
Transparência. Serve de total de controle (denominador) para as análises de emendas: o que a ação
inteira empenhou, liquidou e pagou no ano, contra o que foi para emendas.

Equivale à consulta "Despesas > Programa e Ação" do site
(portaldatransparencia.gov.br/despesas/programa-e-acao?acao=20RP), que é agregada por
ano x função x subfunção x programa x ação. Não traz autor, código de emenda, RP, município
nem documento - para isso, ver o esquema de dados/emendas em analises/comum/emendas.py.

Fonte: api.portaldatransparencia.gov.br
  /api-de-dados/despesas/por-funcional-programatica  (empenhado, liquidado, pago realizados)
  /api-de-dados/orcamento-despesa                    (LOA, atualizado, empenhado, executado por UO)

A chave da API vem da variável de ambiente PORTAL_CHAVE_API (obtida em
portaldatransparencia.gov.br/api-de-dados/cadastrar-email). Nunca escreva a chave no código.

Saídas (em dados/emendas/):
  acoes_funcional_programatica  - ano x função x subfunção x programa x ação, com empenhado,
                                  liquidado e pago
  acoes_orcamento               - ano x órgão x UO x programa x ação, com LOA, dotação
                                  atualizada, empenhado e executado

Uso:
  export PORTAL_CHAVE_API=...
  python baixar_portal_acoes.py --acoes 20RP
  python baixar_portal_acoes.py --acoes 20RP 7K66 00SX --anos 2019 2020 2021
"""
import argparse
import os
import time
from pathlib import Path

import pandas as pd
import requests

API = "https://api.portaldatransparencia.gov.br/api-de-dados"
# Limite de requisições por minuto. O Portal restringe por chave e o teto varia com a hora do dia
# (menor no horário comercial); 80/min fica abaixo do teto diurno documentado pela CGU.
REQ_POR_MINUTO = 80
TENTATIVAS = 5
ANO_INICIAL = 2015  # primeiro ano com detalhamento de documento no Portal


def _sessao(chave):
    s = requests.Session()
    s.headers.update({"chave-api-dados": chave, "accept": "*/*"})
    return s


def get(sessao, caminho, **params):
    """Uma requisição, com espera entre chamadas e repetição em 429/5xx."""
    espera = 60 / REQ_POR_MINUTO
    for tentativa in range(TENTATIVAS):
        time.sleep(espera)
        r = sessao.get(f"{API}/{caminho}", params=params, timeout=120)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            espera = min(60, espera * 3)
            continue
        r.raise_for_status()
    raise RuntimeError(f"{caminho} {params}: {r.status_code} depois de {TENTATIVAS} tentativas")


def paginar(sessao, caminho, **params):
    """Percorre as páginas até vir uma vazia; devolve a lista de registros."""
    fora, pagina = [], 1
    while True:
        lote = get(sessao, caminho, pagina=pagina, **params)
        if not lote:
            return fora
        fora.extend(lote)
        pagina += 1


def valor(serie):
    """'851.292.269,00' -> 851292269.0"""
    return pd.to_numeric(serie.astype(str).str.replace(".", "", regex=False)
                         .str.replace(",", ".", regex=False), errors="coerce")


def funcional_programatica(sessao, acoes, anos):
    linhas = []
    for acao in acoes:
        for ano in anos:
            for r in paginar(sessao, "despesas/por-funcional-programatica", ano=ano, acao=acao):
                linhas.append(r)
            print(f"  funcional-programatica {acao} {ano}: {len(linhas)} linhas acumuladas")
    df = pd.DataFrame(linhas)
    if df.empty:
        return df
    for c in ("empenhado", "liquidado", "pago"):
        df[c] = valor(df[c])
    return df.rename(columns={"codigoFuncao": "cod_funcao", "codigoSubfuncao": "cod_subfuncao",
                              "codigoPrograma": "cod_programa", "codigoAcao": "cod_acao"})


def orcamento(sessao, acoes, anos):
    linhas = []
    for acao in acoes:
        for ano in anos:
            for r in paginar(sessao, "orcamento-despesa", ano=ano, codAcao=acao):
                linhas.append(r)
            print(f"  orcamento-despesa {acao} {ano}: {len(linhas)} linhas acumuladas")
    df = pd.json_normalize(linhas, sep="_")
    if df.empty:
        return df
    return df.rename(columns={"valLoa": "valor_loa", "valAtualizado": "valor_atualizado",
                              "valEmpenhado": "valor_empenhado", "valExecutado": "valor_executado"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--acoes", nargs="+", required=True, help="códigos SIAFI da ação, ex.: 20RP")
    ap.add_argument("--anos", type=int, nargs="*",
                    default=list(range(ANO_INICIAL, pd.Timestamp.today().year + 1)))
    ap.add_argument("--saida", default="dados/emendas")
    args = ap.parse_args()

    chave = os.environ.get("PORTAL_CHAVE_API")
    if not chave:
        raise SystemExit("Defina PORTAL_CHAVE_API com a chave da API do Portal da Transparência.")
    sessao = _sessao(chave)
    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)

    print("Execução realizada (por-funcional-programatica)...")
    fp = funcional_programatica(sessao, args.acoes, args.anos)
    print("Orçamento autorizado (orcamento-despesa)...")
    orc = orcamento(sessao, args.acoes, args.anos)

    for nome, df in (("acoes_funcional_programatica", fp), ("acoes_orcamento", orc)):
        if df.empty:
            print(f"{nome}: vazio, nada a salvar")
            continue
        f = saida / f"{nome}.parquet"
        if f.exists():  # acumula: substitui só as ações e anos recoletados
            antigo = pd.read_parquet(f)
            chaves = ["ano", "cod_acao"] if "cod_acao" in df.columns else ["ano", "acao_codigo"]
            if all(k in antigo.columns for k in chaves):
                novo = set(map(tuple, df[chaves].astype(str).itertuples(index=False)))
                antigo = antigo[~antigo[chaves].astype(str).apply(tuple, axis=1).isin(novo)]
            df = pd.concat([antigo, df], ignore_index=True)
        df.to_parquet(f, index=False)
        print(f"{nome}: {len(df)} linhas -> {f}")


if __name__ == "__main__":
    main()
