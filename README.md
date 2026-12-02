# NorthMart — Data Engineering practical work

One repository for PA1–PA3. **PA1 (tasks 1–5) is complete.**

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# WSL / Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Put the nine Olist CSV files and `json_northmart_seller_profiles.json` in `data/source/`. Do not edit or commit them.

## How to reproduce PA1

From the repository root:

```bash
python src/run_profiling.py
python src/run_build.py
python src/run_benchmark.py
```

| Script | What it does |
| --- | --- |
| `src/run_profiling.py` | Task 1: row/column counts, keys, nulls, FKs, JSON quality |
| `src/run_build.py` | Task 3: `raw` + `mart` in `northmart.duckdb`, prints referential checks |
| `src/run_benchmark.py` | Task 4: export CSV + two Parquet layouts, time the three queries **twice internally** (1 warmup + 5 runs) |

Star schema (task 2): [`architecture/star_schema.md`](architecture/star_schema.md).  
Benchmark table (task 4): [`evidence/benchmark_results.md`](evidence/benchmark_results.md).

Outputs land in `data/curated/`:

- `fact_order_item.csv`
- `fact_order_item.parquet`
- `fact_order_item_partitioned/` (Hive folders `year_month=YYYYMM`)
- `dim_product.parquet` (only for Q3; not part of the size comparison)

---

## PA1 — Task 1 findings

Five concrete findings from DuckDB profiling. **(1) and (2) come from the seller JSON.**

1. **The JSON export is not one row per seller.** `json_northmart_seller_profiles.json` has **3 095** documents but only **3 070** distinct `seller_id` values (**25 extra rows**). Seven of those duplicated sellers even disagree on `profile.tier` across versions. The mart therefore keeps **one record per seller**, taking the latest `updated_at`.
2. **The nested profile was exported carelessly.** `tier` arrives in mixed case (`bronze` / `Bronze` / `BRONZE`, same for silver and gold); **30** documents have a null `shipping` object (so `handling_days` and `carriers` are missing); **141** rows have `joined_on` after `updated_at`; and coverage vs the sellers CSV is incomplete (**40** CSV sellers with no JSON profile, **15** JSON sellers absent from the CSV). Emails are syntactically valid, so the damage is in identity, nesting and vocabulary — not in contact format.
3. **`order_id` + `order_item_id` is a clean grain; several other “keys” are not.** Order items have **112 650** unique pairs and **zero** orphans toward orders, products and sellers. By contrast, `review_id` is **not** unique (**814** duplicate rows), `customer_unique_id` repeats (**3 345** extra rows — returning buyers), and geolocation zip prefixes explode (**1 000 163** rows for **19 015** zips). Geolocation is therefore not a dimension in PA1.
4. **Payments cannot be copied onto the item fact.** There are **103 886** payment rows for **99 440** orders, and **2 961** orders have more than one payment. Joining `payment_value` to items would duplicate merchandise revenue.
5. **The fact will be smaller than the orders file, on purpose.** **775** orders have no item row (603 `unavailable`, 164 `canceled`, plus a handful of `created` / `invoiced` / `shipped`). About **2.98%** of orders lack a customer delivery timestamp, almost entirely on non-delivered statuses (only **8** `delivered` orders are missing that date). Product category is null for **610** products (**1.85%**), and two Portuguese categories (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`) have no English translation.

Row / column counts used above:

| File | Rows | Columns |
| --- | ---: | ---: |
| customers | 99 441 | 5 |
| geolocation | 1 000 163 | 5 |
| orders | 99 441 | 8 |
| order_items | 112 650 | 7 |
| order_payments | 103 886 | 5 |
| order_reviews | 99 224 | 7 |
| products | 32 951 | 9 |
| sellers | 3 095 | 4 |
| category_translation | 71 | 2 |
| seller JSON | 3 095 | 5 nested fields |

---

## PA1 — Task 2 (summary)

- **Grain:** one fact row per order item.
- **Measures:** `item_price`, `freight_value`, `gross_value` (price + freight).
- **Dimensions:** `dim_date` (purchase date), `dim_customer`, `dim_product`, `dim_seller` (CSV + JSON), `dim_order_status`.
- **Non-obvious decision:** do **not** put payments on this fact (see finding 4 and `architecture/star_schema.md`).

---

## PA1 — Task 3 (what the SQL does)

`sql/build_model.sql`:

1. Loads every source file into `raw.*`.
2. Flattens `profile`, `contact` and `shipping` from the JSON; deduplicates with `QUALIFY row_number() ... updated_at DESC`; lower-cases `tier`.
3. Builds surrogate keys (`row_number`, and `YYYYMMDD` for dates). `dim_seller` has an unknown member (`seller_sk = -1`) and a `FULL OUTER JOIN` so JSON-only sellers are kept.
4. Builds `mart.fact_order_item` at item grain with inner joins on date, customer, product and status.
5. Writes `mart.ref_checks`: fact row count **112 650**, **zero** FK orphans.

Reproduce the checks with `python src/run_build.py`.

---

## PA1 — Task 4 (Parquet export and benchmark)

Partition column: **`year_month`** (`YYYYMM` from `date_sk`), because Q1 groups by month and Q2 filters one month.

The script was run **twice**. File sizes did not change. CSV milliseconds jitter; the ranking is stable.

| Layout | Size (MiB) |
| --- | ---: |
| CSV | 13.888 |
| Parquet (one file) | 6.869 |
| Parquet partitioned by `year_month` (24 files) | 6.998 |

Median runtime, second execution (ms):

| Query | CSV | Parquet | Partitioned |
| --- | ---: | ---: | ---: |
| Q1 revenue per month | 251.62 | 9.64 | 16.35 |
| Q2 2017-11 revenue + item count | 277.06 | 10.74 | 12.11 |
| Q3 top 5 categories | 332.91 | 29.20 | 41.69 |

Q2 result: revenue **1,179,143.77**, **8,665** items. Q3: health_beauty, watches_gifts, bed_bath_table, sports_leisure, computers_accessories. Full method and the first-run table: `evidence/benchmark_results.md`.

---

## PA1 — Task 5 (max. 150 words)

NorthMart is better served by a lakehouse than by a warehouse or a data lake alone. Analysts already live on a lake of CSV files and suffer slow, inconsistent joins. A warehouse would give them the star schema we built, but it would hide the storage lesson: the same 112 650 fact rows occupy 13.888 MiB as CSV and 6.869 MiB as one Snappy Parquet file (2.02× smaller), and median Q1 time fell from hundreds of milliseconds on CSV to about 8–10 ms on Parquet. A lake of Hive partitions is not automatically faster: 24 month folders made Q1 slower (~16 ms) than the single Parquet file, because small-file overhead dominates at this volume. A lakehouse keeps those Parquet files, lets DuckDB run warehouse-style SQL on them, and only partitions when the files are large enough to prune.

## PA2 — Task 2: staging e carga incremental

Pré-requisitos: ambiente virtual ativado, base PA2 inicializada por
[setup_pa2_database.py](src/setup_pa2_database.py) e respostas da Task 1 em
`data/raw/orders/date=YYYY-MM-DD/page-*.json`. Não volte a executar o setup
sobre uma base já inicializada.

O modelo [stg_order_items.sql](dbt/models/staging/stg_order_items.sql) lê todas
as páginas da data indicada e cria `staging.stg_order_items` na base PA2.
Não consulta o feed interno da API. Os JSONs originais permanecem intactos.

Execute a partir da raiz do repositório:

```bash
source .venv/bin/activate
cd dbt
dbt run --profiles-dir . --select stg_order_items --vars '{"execution_date": "2018-05-03"}'
cd ..
```

Substitua a data por uma já extraída. A variável é obrigatória; uma pasta
sem arquivos causa erro em vez de reutilizar silenciosamente outro lote.
O staging é substituído a cada execução: repetir a data não acumula linhas,
mas duplicados já existentes na resposta são preservados para os testes.
Uma resposta com `items: []` produz um staging vazio com o mesmo esquema.
Execute uma data de cada vez, inclusive no futuro DAG.

Os tipos foram conferidos nas bases PA1 e PA2 e no
[SQL de construção](sql/build_model.sql):

| Colunas do staging | Tipo | Tratamento |
| --- | --- | --- |
| `order_id`, `customer_id`, `product_id`, `seller_id` | `VARCHAR` | Remove espaços externos; vazio vira `NULL` |
| `order_item_id` | `BIGINT` | Converte somente representações inteiras, sem arredondar IDs fracionários |
| `order_status` | `VARCHAR` | Remove espaços externos e converte para minúsculas |
| `purchase_ts` | `TIMESTAMP` | Converte `order_purchase_timestamp`, sem acrescentar fuso horário |
| `purchase_date`, `execution_date` | `DATE` | Data da compra e data do lote, respectivamente |
| `date_sk` | `INTEGER` | Chave `YYYYMMDD`, como no PA1 |
| `item_price`, `freight_value`, `gross_value` | `DOUBLE` | Mantém o tipo monetário do PA1; bruto = preço + frete |
| `shipping_limit_ts` | `TIMESTAMP` | `NULL` tipado: o contrato da API não fornece esse campo |
| `source_file` | `VARCHAR` | Arquivo de origem para rastrear problemas |

`TRY_CAST` transforma valores não convertíveis em `NULL`. Não há substituição
por zero, remoção de duplicados, descarte de negativos ou joins que escondam
referências inválidas. Estes problemas devem bloquear a carga pelos testes
dbt da Task 3. As chaves naturais são mantidas para testar as referências e,
posteriormente, obter as chaves substitutas das dimensões do PA1.

O staging prepara os registros. O modelo
[fact_order_item.sql](dbt/models/marts/fact_order_item.sql) carrega
incrementalmente `mart.fact_order_item`, obtendo as chaves substitutas das
cinco dimensões existentes, declaradas como fontes em
[sources.yml](dbt/models/sources.yml). As dimensões não são reconstruídas.

A estratégia `delete+insert`, com chave composta `(order_id, order_item_id)`,
substitui somente os itens presentes no lote, numa transação. Novos pares
são inseridos e os outros registros ficam intactos. Assim, repetir uma data
não duplica seus itens e também permite aplicar correções de valores.
Itens ausentes de uma reextração não são removidos da fato; um lote vazio
não altera o histórico. Não há filtro pelo maior timestamp já carregado,
portanto datas anteriores também podem ser processadas.

Para preparar, testar e carregar o lote com a barreira da Task 3, execute
a partir da raiz, com o ambiente virtual ativado:

```bash
python src/run_quality.py --date 2018-05-03 --load-mart
```

Esse comando executa staging → testes do staging → mart e só avança se
todos os testes passarem. Um staging não vazio de outra data também provoca
erro antes de modificar a fato. `unique_key` configura a atualização
incremental, mas não valida duplicados ou chaves nulas dentro do lote.
Executar `dbt run --select +fact_order_item` diretamente ignora a barreira;
use o comando acima para a carga validada. O futuro DAG deve manter a mesma
ordem e interromper a execução em caso de retorno diferente de zero.

Os joins preservam os itens em vez de descartar silenciosamente referências
inexistentes; os testes de integridade devem verificar as chaves naturais
no staging antes da carga. Para vendedores sem correspondência, mantém-se
o membro `-1` do PA1. Os nomes, a ordem e os tipos das 12 colunas da fato
permanecem iguais aos do PA1; `shipping_limit_ts` continua nulo porque a
API não o fornece.

A macro [generate_schema_name.sql](dbt/macros/generate_schema_name.sql) usa
o schema explícito `mart`, em vez de gerar `staging_mart`. O modelo define
`full_refresh: false` para preservar o histórico mesmo se a opção
`--full-refresh` for passada; `on_schema_change: fail` sinaliza divergências
de esquema. Cada execução usa um único lote: mantenha as execuções
sequenciais, inclusive no futuro DAG.

[profiles.yml](dbt/profiles.yml) usa `../northmart_pa2.duckdb` e o modelo usa
`../data/raw/orders`, relativos à pasta `dbt`. Para outros caminhos, defina
`PA2_DB_PATH` e `PA2_RAW_DIR`, preferencialmente com caminhos absolutos.

Verificação automatizada, a partir da raiz:

```bash
python -m unittest discover -s tests -p 'test_pa2_staging.py' -v
python -m unittest discover -s tests -p 'test_pa2_incremental.py' -v
```

O teste usa arquivos e uma base temporários para verificar tipos, limpeza,
cálculo do bruto, preservação de defeitos, paginação, isolamento por data e
reexecução. Não substitui os testes dbt de qualidade da Task 3.

O [teste incremental](tests/test_pa2_incremental.py) constrói uma base
temporária com o SQL e os arquivos locais do PA1. Verifica acúmulo de dias,
backfill fora de ordem, correções sem duplicação, lote vazio, rejeição de
staging de outra data, proteção contra reconstrução e preservação exata
das dimensões e do esquema da fato.

## PA2 — Task 3: testes de qualidade e evidências

Implementados **26 testes dbt**, todos com severidade `error`, sem pacotes
adicionais. Eles são executados sobre o staging antes da carga da fato:

| Requisito | Implementação | Quantidade |
| --- | --- | ---: |
| Unicidade | Par `(order_id, order_item_id)` | 1 |
| Campos obrigatórios | IDs, status, datas, preço, frete e valor bruto | 13 |
| Integridade referencial | Cliente, produto, vendedor, status e data nas dimensões do PA1 | 5 |
| Intervalo aceito | Número do item ≥ 1; preço, frete e bruto ≥ 0; todos finitos | 4 |
| Regra de negócio | Data da compra igual à data solicitada e à data do lote | 1 |
| Regra de negócio | Itens do mesmo pedido com o mesmo cliente, timestamp e status | 1 |
| Consistência do cálculo | Bruto = preço + frete, tolerância de 0,000001 para `DOUBLE` | 1 |

Definições em [schema.yml](dbt/models/staging/schema.yml),
[testes SQL](dbt/tests/) e [finite_minimum.sql](dbt/macros/tests/finite_minimum.sql).
Não há limite superior arbitrário para preços ou fretes. `NaN` e infinitos
falham; valores não convertíveis viram nulos e falham nos testes `not_null`.
O campo `shipping_limit_ts` não recebe `not_null`, pois não existe na API.
Uma resposta válida sem itens pode produzir lote vazio, conforme o contrato
da API; a ausência dos arquivos da extração é um erro de execução.

A regra de cabeçalho reflete o negócio: produtos, vendedores e preços podem
variar entre itens, mas a identidade e o instante da compra são únicos por
pedido. Referências são testadas antes dos joins, inclusive a do vendedor,
para que o membro desconhecido `-1` não esconda um defeito da API.

### Executar e salvar resultados

Com a data já extraída pela Task 1, execute na raiz:

```bash
source .venv/bin/activate
# Prepara o staging e testa, sem alterar a fato:
python src/run_quality.py --date 2018-05-03

# Prepara, testa e carrega a fato somente se todos os testes passarem:
python src/run_quality.py --date 2018-05-03 --load-mart
```

O [runner](src/run_quality.py) devolve código `0` no sucesso e `1` em falha de
dados ou execução. Nenhum mart é chamado se houver falha, erro, warning ou
seleção sem testes. Não usa `--fail-fast`: todos os testes do lote executam
para reunir os defeitos num único relatório. Datas diferentes e reexecuções
devem ser processadas sequencialmente; o staging é compartilhado e DuckDB
aceita somente um escritor. O DAG Airflow continua sendo trabalho da Task 4.

O único arquivo salvo é [evidence/pa2_task3/results.md](evidence/pa2_task3/results.md).
Ele contém o resultado mais recente de cada data: aprovação/reprovação,
quantidade de testes aprovados, estado da carga, contagens da fato antes e
depois e detalhes apenas dos testes que falharam. Reexecutar uma data
substitui sua linha; as outras datas são preservadas.

Logs completos continuam aparecendo no terminal. Os arquivos internos do
dbt são temporários e removidos ao terminar, sem criar pastas por execução.
Em falha de execução, o relatório registra o erro. A mesma linha pode falhar
em vários testes, portanto as contagens de falhas não devem ser somadas
como registros distintos.

As opções `--database`, `--raw-dir` e `--evidence-dir` permitem usar caminhos
alternativos. Também são aceitas `PA2_DB_PATH` e `PA2_RAW_DIR`. Caminhos relativos
dessas opções são resolvidos a partir da pasta de onde o runner é chamado.

### Verificar a barreira

```bash
python -m unittest discover -s tests -p 'test_pa2_quality.py' -v
```

O [teste de integração](tests/test_pa2_quality.py) usa uma base temporária:
carrega um lote válido, injeta duplicados, nulos, órfãos, números inválidos e
datas/cabeçalhos inconsistentes; verifica que os testes falham, que o mart
não é executado e que o conteúdo da fato permanece exatamente igual.
Também verifica o registro de uma falha por ausência de arquivos raw.


## PA2 — Task 4: Orquestração (Airflow)

A orquestração do pipeline ELT diário é gerida pelo **Apache Airflow** através da DAG `northmart_elt`, localizada em `airflow/dags/northmart_elt.py`. 

A pipeline executa as seguintes tarefas em sequência para cada dia de processamento:
1. **Extração (`extract`)**: Recolhe os pedidos da API local e guarda na camada *raw* (`data/raw/orders/date=YYYY-MM-DD/`).
2. **Staging (`load_staging`)**: Carrega os dados para o modelo de staging do dbt (`staging.stg_order_items`).
3. **Barreira de Qualidade (`test_staging`)**: Executa os 26 testes de qualidade dbt sobre o staging. **Se qualquer teste falhar, a execução é interrompida imediatamente**, protegendo as tabelas finais.
4. **Transformação e Carga Incremental (`transform_marts`)**: Atualiza incrementalmente a tabela de factos (`mart.fact_order_item`) utilizando a estratégia `delete+insert` com base nas chaves compostas.

---

## PA2 — Task 5: Identificação de Dados Corrompidos (Incident Handling)

Para validar a robustez da barreira de qualidade do pipeline, foi executado um *backfill* cobrindo o período de 14 dias (`2018-05-01` a `2018-05-14`). 

Durante a varredura automatizada, o pipeline processou com sucesso os dias anteriores até embater no dia corrompido. Os testes de qualidade do dbt dispararam erros de validação (incluindo falhas em `unique_order_item`, `not_null_customer_id` e limites numéricos), bloqueando a propagação de dados corrompidos para a camada de *mart*:

- **Data do Incidente (Dia Corrompido):** `2018-05-09`
- **Comportamento Observado:** A extração e o staging concluíram com sucesso, mas os testes de asserção do dbt detetaram violações críticas nas regras de integridade e unicidade dos dados, interrompendo a DAG e prevenindo a corrupção da tabela de factos.

---

## PA2 — Task 6: Desempenho e Otimização

A tarefa mais lenta de todo o pipeline é a **Extração de Dados da API** (`extract`), devido à natureza sequencial das requisições HTTP por página e à latência de rede inerente à comunicação síncrona. 

**Proposta de Otimização:** 
Substituir as chamadas síncronas por extração concorrente ou assíncrona (utilizando bibliotecas como `asyncio` e `httpx`), permitindo descarregar múltiplas páginas em paralelo para a camada *raw* e reduzindo drasticamente o tempo total de execução por lote diário.

---

## PA3 — Part A, Task 1: personal data inventory

Full field-by-field inventory of `raw.orders`, `raw.customers`, and
`raw.seller_profiles`:
[`architecture/personal_data_inventory.md`](architecture/personal_data_inventory.md).

Every column is classified as `identifier`, `quasi-identifier`, or
`non-personal`. Kept fields have a purpose and a retention period (90 days
in raw for replay, 24 months in marts for analytics). Direct contact data
(`contact.email`, `contact.phone`) and fine-grained customer location
(`customer_zip_code_prefix`, `customer_city`) are not kept in marts.

---

## PA3 — Part A, Task 2: protection in the pipeline

The analytical customer mart is [`dim_customer_anon`](dbt/models/marts/dim_customer_anon.sql),
built from [`stg_customers`](dbt/models/staging/stg_customers.sql).

| Requirement | What the models do |
| --- | --- |
| Customer identifier | `customer_id` and `customer_unique_id` are replaced by `sha256(secret \|\| 0x1F \|\| value)` via the [`keyed_hash`](dbt/macros/keyed_hash.sql) macro. DuckDB 2.0 has `sha256()` and no `hmac()`, so the secret is a key prefix, not a hardcoded salt. |
| Customer location | Only `customer_state` (UF) is kept. Zip prefix and city are never selected. |
| Free text | [`stg_order_reviews`](dbt/models/staging/stg_order_reviews.sql) selects score and timestamps only. `review_comment_title` and `review_comment_message` are not in any SELECT. There is no review mart, so comments cannot reach `mart.*`. |

PA2 models (`stg_order_items`, `fact_order_item`) are unchanged: the daily
quality gate still checks the **source** `customer_id` against
`mart.dim_customer`. Analysts must use `mart.dim_customer_anon` for
reporting, not the PA1 dimension.

### Environment variable (not in this repository)

Set **`NORTHMART_HASH_KEY`** in the operating system, the shell, or a
secrets manager. Do **not** put it in git, in `profiles.yml`, in dbt
`vars`, or in a committed `.env`. `.env` is gitignored if you use a local
file for convenience.

```bash
# Linux / WSL (current shell only)
export NORTHMART_HASH_KEY='...'   # long random string from a secrets manager

# Windows PowerShell (current session only)
$env:NORTHMART_HASH_KEY = '...'
```

Then, from the repository root, with the PA2 database already built:

```bash
cd dbt
dbt run --profiles-dir . --select stg_customers dim_customer_anon stg_order_reviews
```

The key is required only when compiling `stg_customers` /
`dim_customer_anon`. `dbt run --select stg_order_items` does not need it.

### Why the analytical output is anonymized (not identifiable or merely pseudonymous)

`mart.dim_customer_anon` does not contain a direct identifier: the source
`customer_id` / `customer_unique_id` are gone. A plain SHA-256 of those
values would still be **pseudonymous**, because the Olist IDs are public
and a rainbow table would recover them. The digest is **keyed**. Without
`NORTHMART_HASH_KEY`, an analyst who only has the mart cannot invert the
hash or match it to the raw files. The key is not stored in DuckDB and is
not in the repository, so the analytical database itself has no mapping
table.

What remains is too weak to identify a buyer. Location is a Brazilian
state (tens of millions of residents per typical UF), not zip + city.
Review comments — the only free-text fields that routinely hold names and
addresses — are not loaded into marts at all. Seller email and phone were
already excluded from `dim_seller`.

Together, that is anonymized **analytical output**: there is no reasonably
likely means for someone who can query only `mart.dim_customer_anon` (and
the existing fact, which stores `customer_sk` but not the source ID) to
re-identify a customer, provided they do not also have the secret key and
the raw layer. The raw CSVs and `mart.dim_customer` remain identifiable;
they are operational, not the analytical product of Task 2.
## PA3 — Part A, Task 3: customer erasure

- **Target customer:** `customer_id = 690172ab319622688d3b4df42f676898` (keyed hash `8a4d656fccf824a0230d9fa7ceb3da0a6db288b1d22cfe0d4725337557749503` with `NORTHMART_HASH_KEY`).
- **Deletion execution:** ran [`sql/erase_customer.sql`](sql/erase_customer.sql) (children first across `mart`, `staging`, and `raw` in `northmart_pa2.duckdb`) and removed the target customer's order rows (`112,649` → `112,646` rows) from `data/curated/fact_order_item.parquet` and `data/curated/fact_order_item.csv`.
- **Evidence:** before-and-after snapshots recorded in [`evidence/pa3_task3/before_erasure.txt`](evidence/pa3_task3/before_erasure.txt) and [`evidence/pa3_task3/after_erasure.txt`](evidence/pa3_task3/after_erasure.txt).
