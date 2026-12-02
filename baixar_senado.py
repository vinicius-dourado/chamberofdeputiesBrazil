"""
Senadores e filiações partidárias com datas (Dados Abertos do Senado:
https://legis.senado.leg.br/dadosabertos).

Saídas (em dados/senado/), em Parquet:
  senadores             - um senador por linha, com as UFs e legislaturas dos mandatos do período
  senadores_filiacoes   - (codigo, sigla, data_filiacao, data_desfiliacao), de /senador/{codigo}/filiacoes

Inclui titulares e suplentes que exerceram mandato nas legislaturas pedidas: o suplente pode
ser autor de emenda quando está em exercício.

Uso:
  python baixar_senado.py                       # legislaturas 54 a 57 (emendas de 2015 em diante)
  python baixar_senado.py --legislaturas 56 57
"""
import argparse
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

API = "https://legis.senado.leg.br/dadosabertos"
SAIDA = Path(__file__).resolve().parent / "dados" / "senado"
SESSION = requests.Session()
SESSION.headers.update({"Accept": "application/json", "User-Agent": "pesquisa-academica/1.0"})


def get(caminho, tentativas=6):
    for i in range(tentativas):
        try:
            r = SESSION.get(f"{API}/{caminho}", timeout=120)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
        except (requests.RequestException, ValueError):
            pass
        time.sleep(2 ** i)
    raise RuntimeError(f"falhou: {caminho}")


def lista(x):
    """A API devolve um objeto quando há um só item e uma lista quando há vários."""
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def senadores(leg_ini, leg_fim):
    js = get(f"senador/lista/legislatura/{leg_ini}/{leg_fim}")
    linhas = []
    for p in lista(js["ListaParlamentarLegislatura"]["Parlamentares"]["Parlamentar"]):
        ident = p["IdentificacaoParlamentar"]
        mandatos = lista((p.get("Mandatos") or {}).get("Mandato"))
        linhas.append({
            "codigo": str(ident["CodigoParlamentar"]),
            "nome": ident.get("NomeParlamentar"),
            "nome_completo": ident.get("NomeCompletoParlamentar"),
            "sexo": ident.get("SexoParlamentar"),
            "sigla_atual": ident.get("SiglaPartidoParlamentar"),
            "ufs": ",".join(sorted({m.get("UfParlamentar") for m in mandatos if m.get("UfParlamentar")})),
            "participacoes": ",".join(sorted({m.get("DescricaoParticipacao", "") for m in mandatos})),
        })
    return pd.DataFrame(linhas).drop_duplicates("codigo")


def filiacoes(codigo):
    js = get(f"senador/{codigo}/filiacoes")
    if not js:
        return []
    parl = js.get("FiliacaoParlamentar", {}).get("Parlamentar", {})
    out = []
    for f in lista((parl.get("Filiacoes") or {}).get("Filiacao")):
        partido = f.get("Partido") or {}
        out.append({"codigo": str(codigo), "nome": parl.get("Nome"),
                    "sigla": partido.get("SiglaPartido"), "nome_partido": partido.get("NomePartido"),
                    "data_filiacao": f.get("DataFiliacao"), "data_desfiliacao": f.get("DataDesfiliacao")})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legislaturas", nargs=2, type=int, default=[54, 57], metavar=("INI", "FIM"))
    a = ap.parse_args()
    SAIDA.mkdir(parents=True, exist_ok=True)
    sen = senadores(*a.legislaturas)
    sen.to_parquet(SAIDA / "senadores.parquet", index=False)
    print(f"  -> senadores: {len(sen):,}")
    with ThreadPoolExecutor(8) as ex:
        fil = [x for lst in ex.map(filiacoes, sen["codigo"]) for x in lst]
    fil = pd.DataFrame(fil, columns=["codigo", "nome", "sigla", "nome_partido", "data_filiacao", "data_desfiliacao"])
    fil.to_parquet(SAIDA / "senadores_filiacoes.parquet", index=False)
    sem = len(set(sen["codigo"]) - set(fil["codigo"]))
    print(f"  -> senadores_filiacoes: {len(fil):,} ({sem} senadores sem filiação registrada)")


if __name__ == "__main__":
    main()
