"""
Publica as dimensões de parlamentares em $DATA_ROOT/gold/dimensoes/ (dono: este repositório;
ver emendas-parlamentares/docs/CONTRATO.md §3).

Saídas:
  deputado.parquet   - um deputado por linha (id da API da Câmara), com UF, nome civil, cpf_hash e
                       as legislaturas 53–57 em que aparece
  senador.parquet    - um senador por linha (código do Senado), com UFs dos mandatos
  filiacao.parquet   - filiação partidária com vigência (SCD2) de deputados e senadores:
                       casa, parlamentar_id, nome, sigla, sigla_linhagem, valido_de, valido_ate
                       (valido_ate exclusivo; último período aberto). Ver analises/comum/filiacao.py

Antes, atualize as fontes:
  python baixar_legislatura.py               # legislatura atual (deputados_partidos com o histórico)
  python baixar_senado.py

Uso:
  python publicar_dimensoes.py               # escreve em $DATA_ROOT/gold/dimensoes
  python publicar_dimensoes.py --destino DIR # outro diretório (teste)
"""
import argparse
import re

import pandas as pd

from analises.comum import config, filiacao


def deputados() -> pd.DataFrame:
    partes = []
    for f in sorted(config.DADOS.glob("leg*/deputados.parquet")):
        leg = int(re.search(r"leg(\d+)", str(f)).group(1))
        d = pd.read_parquet(f, columns=["id", "nome", "nomeCivil", "siglaUf", "sexo", "dataNascimento"])
        comp = f.with_name("deputados_complemento.parquet")
        if comp.exists():
            d = d.merge(pd.read_parquet(comp, columns=["id", "cpf_hash"]), on="id", how="left")
        partes.append(d.assign(legislatura=leg))
    d = pd.concat(partes, ignore_index=True).sort_values("legislatura")
    legs = d.groupby("id")["legislatura"].agg(lambda s: ",".join(map(str, sorted(set(s)))))
    ufs = d.groupby("id")["siglaUf"].agg(lambda s: ",".join(sorted(set(s.dropna()))))
    ult = d.groupby("id").last()
    out = pd.DataFrame({
        "deputado_id": ult.index.astype(str), "nome": ult["nome"].str.strip().values,
        "nome_civil": ult["nomeCivil"].values, "uf": ult["siglaUf"].values, "ufs": ufs.values,
        "sexo": ult["sexo"].values, "data_nascimento": ult["dataNascimento"].values,
        "cpf_hash": ult["cpf_hash"].values if "cpf_hash" in ult else None,
        "legislaturas": legs.values,
    })
    return out


def senadores() -> pd.DataFrame:
    s = pd.read_parquet(config.DADOS / "senado" / "senadores.parquet")
    return s.rename(columns={"codigo": "senador_id"})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--destino", help="padrão: $DATA_ROOT/gold/dimensoes")
    a = ap.parse_args()
    destino = a.destino or (f"{config.DATA_ROOT}/gold/dimensoes" if config.DATA_ROOT else None)
    if not destino:
        raise SystemExit("defina DATA_ROOT (ou use --destino)")
    if "://" not in destino:
        from pathlib import Path
        Path(destino).mkdir(parents=True, exist_ok=True)

    tabelas = {
        "deputado": deputados(),
        "senador": senadores(),
        "filiacao": pd.concat([filiacao.deputados(config.DADOS), filiacao.senadores(config.DADOS)],
                              ignore_index=True),
    }
    for nome, df in tabelas.items():
        df.to_parquet(f"{destino}/{nome}.parquet", index=False)
        print(f"  -> {destino}/{nome}.parquet: {len(df):,} linhas")
    f = tabelas["filiacao"]
    for casa, g in f.groupby("casa"):
        print(f"     filiação {casa}: {g['parlamentar_id'].nunique():,} parlamentares, "
              f"{len(g) - g['parlamentar_id'].nunique():,} trocas de partido")


if __name__ == "__main__":
    main()
