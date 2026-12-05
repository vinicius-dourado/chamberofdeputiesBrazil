# dados/emendas — fontes, cadeia de documentos e armadilhas

Lacuna **L6** do `docs/desenhos-de-pesquisa-fronteiras.md`. O esquema de saída esperado está em
`analises/comum/emendas.py`; esta pasta ainda não o tem. O que existe hoje é a camada `bronze/`
(coletada por um pipeline externo a este repositório) mais duas tabelas por ação coletadas por
`baixar_portal_acoes.py`.

## O que já está em bronze/

| Tabela | Linhas | Anos | O quê |
|---|---|---|---|
| `portal_transparencia` | 17.871 | 2022–2024 | Uma linha por emenda × ano: código, tipo, autor, localidade, função/subfunção, valores empenhado/liquidado/pago e restos. **Sem ação e sem documento.** |
| `portal_transparencia_documentos` | 1.573 | 2022–2024 | Cadeia emenda → documento. **Praticamente vazia**: cobre 55, 50 e 71 emendas em 2022, 2023 e 2024, de ~6.000 por ano (~1%). |
| `portal_transparencia_detalhe_empenho` | 458.225 | 2015–2026 | Detalhe por NE: ação, autor, favorecido, UF, data, localizador, plano orçamentário. É aqui que a **ação** aparece. |
| `portal_transparencia_doc_relacionados` | 437.719 | 2015–2026 | Documentos relacionados a cada OB. `nome_emenda` guarda só o **tipo** (Individual/Bancada), não o código. A data é a do NE, não a do OB. |
| `siop` | 9.675 | 2022–2025 | Agregado por órgão/UO/função/programa/ação/PO. **Não é a ação inteira**, é a fatia de emenda (ver abaixo). |
| `pncp`, `transferegov` | — | 2022–2026 | Contratos e documentos hábeis, para o destino final do recurso. |

## Cadeia de documentos na API do Portal

A ligação que os desenhos exigem (autor × emenda × RP × beneficiário × **data de cada fase**)
existe inteira na API e está apenas **não coletada**. Medido em piloto de 147 emendas de
subfunção "Educação básica" (2022–2024), em 2026-12-05:

- `GET /api-de-dados/emendas/documentos/{codigo}` devolveu documentos para **147 de 147 emendas
  (100%)**: 8.293 linhas, 7.026 documentos distintos — 2.257 empenhos, 2.913 liquidações e
  1.856 pagamentos, com data de cada um, de 14/02/2022 a 19/11/2026.
- **É a fonte da data de pagamento (OB)**, que `doc_relacionados` não tem. Resolve o P2
  (deputado × dia) e o desenho 6-c.1.

Custo medido: ~5,4 requisições por emenda (páginas de 15 registros). Para as 17.871 emendas de
2022–2024 isso dá ~96 mil requisições, ~20 h a 80 req/min. O endpoint **não devolve valor**: o
valor por documento exige uma segunda chamada (`/despesas/documentos/{codigo}`, ~20 OBs por
emenda com pagamento), o que multiplica o custo. Os valores de **empenho** já estão cobertos por
`detalhe_empenho`; o que falta é o valor por **OB**.

## Armadilhas confirmadas

1. **`emendas/documentos` repete documento.** 8.293 linhas para 6.857 documentos distintos
   (82,7% únicos): cada linha tem `id` próprio, mas o mesmo `codigoDocumento` reaparece. Deduplique
   por `(cod_emenda, codigoDocumento, fase)` antes de somar qualquer coisa.
2. **Estornos e cancelamentos vêm juntos.** `especieTipo = "Estorno / Cancelamento"` (46 das 1.858
   linhas de pagamento no piloto). Têm de ser abatidos, não somados.
3. **`valor_decimal` nulo em 2015, 2024 e 2025** em `detalhe_empenho` (10.224 + 43.004 + 97.610
   linhas). Não é dado faltante: é falha de conversão do texto (`"90.269,84"`), que está presente.
   Corrija no pipeline que gera o bronze e regenere; não edite o parquet.
4. **O SIOP do bronze não é o total da ação.** Para a 20RP em 2023 ele traz R$ 15,8 mi de
   empenhado, contra R$ 851,3 mi da ação inteira no Portal. Use `acoes_funcional_programatica`
   como denominador.
5. **Ação muda de programa.** A 20RP passou por 2030 → 2080 → 5011 → 5111 entre 2015 e 2026.
   Agregue séries por `cod_acao`, nunca por programa.
6. **A consulta "Despesas > Programa e Ação" do site não serve para L6.** Ela é
   `/despesas/por-funcional-programatica`: ano × função × subfunção × programa × ação, com
   empenhado, liquidado e pago. Sem autor, código de emenda, RP, município ou documento.

## Ação 20RP — Apoio à Infraestrutura para a Educação Básica (FNDE)

Coletada em `acoes_funcional_programatica.parquet`. Não é a ação do "orçamento secreto" (essa é
7K66 / 00SX, Apoio a Projetos de Desenvolvimento Sustentável Local Integrado). Emenda é uma
fração pequena dela: a ação empenha de R$ 0,6 bi a R$ 1,9 bi por ano, enquanto os empenhos de
emenda da ação presentes em `detalhe_empenho` somam de R$ 3 mi a R$ 226 mi. No piloto, 27 das 147
emendas de educação básica tiveram NE casado com a 20RP (16 em 2022, 4 em 2023, 7 em 2024).

## Chave da API

`PORTAL_CHAVE_API`, obtida em `portaldatransparencia.gov.br/api-de-dados/cadastrar-email`. O
cabeçalho é `chave-api-dados`; a API rejeita `Authorization: Bearer` com 401. A chave **não é
versionada**: grave-a como *network secret* do ambiente cloud (host
`api.portaldatransparencia.gov.br`, cabeçalho `chave-api-dados`).
