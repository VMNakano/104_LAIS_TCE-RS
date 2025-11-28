# Referência API Interna


## [POST] /search

Endpoint para busca e filtro de itens.


### INPUTS

- `item_description` (string)
    - *obrigatório*
    - descrição do produto
    - DS_ITEM

- `item_unit` (string)
    - filtro opcional
    - unidade de medida
    - SG_UNIDADE_MEDIDA

- `range_date` (string)
    - filtro opcional
    - formato: "YYYY-MM-DD,YYYY-MM-DD" "Data Inicial,Data Final"
    - DT_ABERTURA

- `region_geo` (string)
    - filtro opcional
    - região geográfica intermediária - IBGE
    - CD_GEOCODI
    - possíveis valores:
        - 'Porto Alegre', 'Passo Fundo', 'Ijuí', 'Caxias do Sul', 'Santa Cruz do Sul - Lajeado', 'Santa Maria', 'Pelotas', 'Uruguaiana'

- `quantity_min` (string)
    - filtro opcional
    - Quantidade Mínima de Unidades
    - String contendo número inteiro quando preenchido
    - None quando vazio

- `quantity_max` (string)
    - filtro opcional
    - Quantidade Máxima de Unidades
    - String contendo número inteiro quando preenchido
    - None quando vazio

- `max_variation_coefficient` (float)
   - valor padrão: 0.25
   - representa o nível máximo que o coeficiente de dispersão deve ter no resultado (desvio padrão dividido pela média de preços)
   - usado para remover outliers e calcular a mediana saneada

- `distance_metric` (string)
    - filtro opcional
    - Possíveis valores: 'Cosseno' e 'Euclidiano'
    - Indica o tipo de medida para calcular as distâncias

- `similarity_threshold` (float)
    - filtro opcional
    - Indica o valor máximo de distância - euclideana ou de cosseno - onde será aplicado um corte na busca

- `string_similarity_threshold` (string)
    - filtro opcional
    - Controla a limpeza da busca, após a realização do corte do threshold

- `items_remove` (string)
    - filtro opcional
    - lista contendo valores de `indexItem` ex: "2133,1222,333"
    - os items contidos nesse parâmetro devem ser removidos do output
    

**Parametros de algoritmo**

- `distance_metric` (string)
  - valor padrão: 'Cosseno'
  - representa a métrica de distância a ser utilizada.
  - o threshold de corte das distâncias é atualmente o mesmo para ambas as métricas. SIMILARITY_THRESHOLD=0.01
  - possíveis valores:
    - 'Cosseno', 'Euclideana'

- `similarity_threshold` (string)
  - valor padrão: 0.01
  - parametro que representa o threshold a ser aplicado na busca
  - o algoritmo irá retornar todos os itens similares ao produto buscado, dentro deste raio de similaridade informado

- `string_similarity_threshold (float)`
  - valor padrão: 0.09
  - este parâmetro controla a limpeza da busca feita após a aplicação do `similarity_threshold`
  - a similaridade das strings para a query é calculada e caso o coeficiente de variação seja maior que
    este threshold, é feito um corte e as strings mais diversas são eliminadas.

### OUTPUT

Response body

````
{
  "item_description": "(string) item selecionado que originou a busca",
  "items": [
    {
      "indexItem": "(integer) indice item licitacon",
      "itemDesc": "(string) descrição item",
      "distCol": "(double) distancia calculada modelo",
      "itemUnit": "(string) unidade de medida",
      "itemPrice": "(double) preço unitário item",
      "itemsQuantity": "(double) quantidade de itens da licitação",
      "idLicitation": "(integer) ID da licitação",
      "numberLicitation": "(integer) Número da licitação",
      "modalityLicitation": "(string) Modalidade da licitação",
      "openingDateLicitation": "(string) Data de abertura da licitação",
      "yearLicitation": "(string) Ano da licitação, somente o ano YYYY",
      "nameAgencyLicitation": "(string) Nome do órgão. (PM significa prefeitura municipal, CM significa câmara municipal, mas pode ter outros órgãos, fundações, empresas públicas, etc.)  Na bae original isso é a coluna `NOME`",
      "regionGeo": "(string) Nome do município"
    },
    "original_stats": {
      "count": "(integer) quantidade original de itens",
      "mean": "(double) média original",
      "median": "(double) mediana original",
      "stddev": "(double) desvio padrão original",
      "variation_coefficient": "(double) coeficiente de variação original"
      "search_cohesion_index": "(float) indice de coesão/proximidade das strings na busca original"
    },
    "consolidated_stats": {
      "count": "(integer) quantidade saneada de itens",
      "mean": "(double) média saneada",
      "median": "(double) mediana saneada",
      "stddev": "(double) desvio padrão saneado",
      "variation_coefficient": "(double) coeficiente de variação saneado"
      "search_cohesion_index": "(float) indice de coesão/proximidade das strings no resultado saneado"
    }
  ]
}
````


## [GET] /random_search

Endpoint que retorna o resultado de busca em um item aleatório


### INPUT
- `items_remove` (string)
    - filtro opcional
    - lista contendo valores de `indexItem` ex: "2133,1222,333"
    - os items contidos nesse parâmetro devem ser removidos do output


### OUTPUT

````
{
  "item_description": "(string) item selecionado que originou a busca",
  "item_unit": "(string) unidade do item selecionado",
  "item_price": "(float) preço do item aleatório selecionado",
  "is_overpriced" : "(bool) indica se o preço do item buscado está com sobrepreço",
  "items": [
    {
      "indexItem": "(integer) indice item licitacon",
      "itemDesc": "(string) descrição item",
      "distCol": "(double) distancia calculada modelo",
      "itemUnit": "(string) unidade de medida",
      "itemPrice": "(double) preço unitário item",
      "itemsQuantity": "(double) quantidade de itens da licitação",
      "nameAgencyLicitation": "(string) nome do orgão da licitação"
      "idLicitation": "(integer) ID da licitação",
      "numberLicitation": "(integer) Número da licitação",
      "modalityLicitation": "(string) Modalidade da licitação",
      "openingDateLicitation": "(string) Data de abertura da licitação",
      "yearLicitation": "(string) Ano da licitação, somente o ano YYYY",
      "nameAgencyLicitation": "(string) Nome do órgão.",
      "regionGeo": "(string) Nome do município"    
    },
    "original_stats": {
      "count": "(integer) quantidade original de itens",
      "mean": "(double) média original",
      "median": "(double) mediana original",
      "stddev": "(double) desvio padrão original",
      "variation_coefficient": "(double) coeficiente de variação original"
    },
    "consolidated_stats": {
      "count": "(integer) quantidade saneada de itens",
      "mean": "(double) média saneada",
      "median": "(double) mediana saneada",
      "stddev": "(double) desvio padrão saneado",
      "variation_coefficient": "(double) coeficiente de variação saneado"
    }
  ]
}
````
