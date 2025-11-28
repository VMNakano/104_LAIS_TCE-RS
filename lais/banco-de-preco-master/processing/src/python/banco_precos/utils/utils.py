""" Utilitarian classes and functions

The most important function in this module is `is_product`, a function that indicates if
  an item in a bidding is a product, rather than a service.
"""

import re
import pandas as pd
from unicodedata import normalize


def is_valid_nat_despesa(nat_despesa,
                         valid_endings=['30', '32', '52', 'nan', 'none'],
                         invalid_endings=['39']):
    """Indicates which samples have a valid NATUREZA_DESPESA, according to the informed criteria

    Parameters
    ----------
    nat_despesa: str
        NATUREZA_DESPESA of an item extracted from LicitaCon
    valid_endings: list
        List of strings indicating the valid endings for field NATUREZA_DESPESA
    invalid_endings: list
        List of strings indicating the invalid endings for field NATUREZA_DESPESA

    Returns
    -------
    pandas Series
        Boolean Series indicating whether nat_despesa has a valid (True) or invalid (False) ending

    """

    nat_ending_valid = False
    nat_ending_excluded = False

    for nat in str(nat_despesa).split(','):

        if ~nat_ending_valid:
            # Does NATUREZA_DESPESA ends in any of the valid endings?
            for str_end in valid_endings:
                if bool(re.search('%s$' % str_end, nat.strip())):
                    nat_ending_valid = True

        # If NATUREZA_DESPESA ends in one of the invalid endings, it should be excluded
        for str_end_exclude in invalid_endings:
            if bool(re.search('%s$' % str_end_exclude, nat.strip())):
                nat_ending_excluded = (nat_ending_excluded | True)

    is_valid = bool(nat_ending_valid & ~nat_ending_excluded)
    return is_valid


def is_product_original(item,
               nat_despesa_valid_endings=['30', '32', '52', 'nan', 'none'],
               nat_despesa_invalid_endings=['39']):
    """Filter DataFrame to return only items we want to represent as products

    The filter considers three criteria:
    1. DS_TP_OBJETO = 'Compras'
    2. DS_TP_OBJETO = 'Compras e Outros Serviços' with additional filters:
       - NATUREZA_DESPESA ends in '30', '32', '52' or is 'nan'
       - NATUREZA_DESPESA does not end in '39'
    3. DS_OBJETO does not represent a service (regex filters)

    Parameters
    ----------
    item : pandas Series
        One item extracted from LicitaCon
    nat_despesa_valid_endings: list
        List of strings indicating the valid endings for field NATUREZA_DESPESA
    nat_despesa_invalid_endings: list
        List of strings indicating the invalid endings for field NATUREZA_DESPESA

    Returns
    -------
    pandas Series
        Boolean series indicating whether an item is a product (True) or not (False)

    Examples
    --------

    Example usage:
    >>> df['is_produto'] = df.apply(is_product, axis=1)

    """

    is_product = False

    is_compras = (item['TP_OBJETO'] == 'COM')
    is_compras_servicos = (item['TP_OBJETO'] == 'CSE')

    if is_compras:
        is_product = True

    if is_compras_servicos and is_valid_nat_despesa(item['NATUREZA_DESPESA']):
        is_product = True

    # Remove service items
    is_ds_object_service = (bool(re.search('serviç', str(item['DS_OBJETO']).lower())) or
                            bool(re.search('servic', str(item['DS_OBJETO']).lower())) or
                            bool(re.search('execu', str(item['DS_OBJETO']).lower())))

    # An exception to the rule above are items with description like "serviços de fornecimento de medicamentos".
    #  Despite the word `serviço`, these items represent medicines (products).
    is_ds_object_service = \
        (is_ds_object_service and
         not bool(re.search('medicam', str(item['DS_OBJETO']).lower())) and
         not bool(re.search('expedien', str(item['DS_OBJETO']).lower())))

    return (is_product and not is_ds_object_service)


def is_product_sem_filtro(item,
               nat_despesa_valid_endings=['30', '32', '52', 'nan', 'none'],
               nat_despesa_invalid_endings=['39']):
    """Filter DataFrame to return only items we want to represent as products

    The filter considers three criteria:
    1. DS_TP_OBJETO = 'Compras'
    2. DS_TP_OBJETO = 'Compras e Outros Serviços' with additional filters:
       - NATUREZA_DESPESA ends in '30', '32', '52' or is 'nan'
       - NATUREZA_DESPESA does not end in '39'
    3. DS_OBJETO does not represent a service (regex filters)

    Parameters
    ----------
    item : pandas Series
        One item extracted from LicitaCon
    nat_despesa_valid_endings: list
        List of strings indicating the valid endings for field NATUREZA_DESPESA
    nat_despesa_invalid_endings: list
        List of strings indicating the invalid endings for field NATUREZA_DESPESA

    Returns
    -------
    pandas Series
        Boolean series indicating whether an item is a product (True) or not (False)

    Examples
    --------

    Example usage:
    >>> df['is_produto'] = df.apply(is_product, axis=1)

    """

    is_product = not (item['TP_OBJETO'] == 'OSE')

    return (is_product)

def is_product(item,
               nat_despesa_valid_endings=['30', '32', '52', 'nan', 'none'],
               nat_despesa_invalid_endings=['39']):
    """Filter DataFrame to return only items we want to represent as products

    The filter considers three criteria:
    1. DS_TP_OBJETO = 'Compras'
    2. DS_TP_OBJETO = 'Compras e Outros Serviços' with additional filters:
       - NATUREZA_DESPESA ends in '30', '32', '52' or is 'nan'
       - NATUREZA_DESPESA does not end in '39'
    3. DS_OBJETO does not represent a service (regex filters)

    Parameters
    ----------
    item : pandas Series
        One item extracted from LicitaCon
    nat_despesa_valid_endings: list
        List of strings indicating the valid endings for field NATUREZA_DESPESA
    nat_despesa_invalid_endings: list
        List of strings indicating the invalid endings for field NATUREZA_DESPESA

    Returns
    -------
    pandas Series
        Boolean series indicating whether an item is a product (True) or not (False)

    Examples
    --------

    Example usage:
    >>> df['is_produto'] = df.apply(is_product, axis=1)

    """
    WORD_SERVICE_INICIO = ['(a|)plainar',
                        'aplic(\.|acao)',
                        '(|des)monta(r|g)',
                        '(|re)bobinag',
                        'acabamento',
                        'afericao',
                        'ambulatori(o|al)',
                        'ancoragem',
                        'aplica(r|cao)',
                        'assentamento',
                        'assessoria',
                        'atendimento',
                        'castracao',
                        'concretagem',
                        '(re|)compactacao',
                        'consert(o|ar)',
                        'constru(ir|cao)',
                        'consultoria',
                        'contratacao',
                        'curso ',
                        'demolicao de',
                        'diagnostico',
                        'elaboracao',
                        'encadernacao',
                        'espalhamento',
                        'escava(r|cao)',
                        'execu',
                        'fabr(\.|ic\.|icacao)',
                        'higienizacao',
                        'hora(|s)',
                        'hospedag',
                        'inscricao',
                        'inspecao',
                        'impermeabilizacao',
                        'lava(cao|g)',
                        'lacamento',
                        'limpeza',
                        'linha',
                        'lubrificar',
                        'manutencao',
                        'ministrar',
                        'pagamento',
                        'participacao',
                        'passage',
                        'pavimentacao',
                        'pintura',
                        'plotag',
                        'poli(r|mento)',
                        'prepara(r|cao)',
                        'prestacao',
                        'publicacao',
                        'recupera(r|cao)',
                        'regularizacao',
                        'remo(ver|cao)',
                        'repar(ar|acao|o)',
                        'retificar',
                        'retira(r|da)'
                        'sinaliza(r|cao)',
                        'sistema(|s)',
                        'seguro',
                        'substitui(r|cao)',
                        'telhamento',
                        'transporte',
                        'troca(|r)']

    WORD_SERVICE_MEIO = ['arbitragem',
                        'assinatura',
                        '(re|)aterro',
                        'chapisco',
                        'coloca(do|cao)',
                        'concessao de licenca',
                        'consulta',
                        'empreitada',
                        '(?=.*?fornecimento)(?=.*?(energia|agua)).',  # fornecimento junto com energia ou água
                        'implanta(do|r|cao)',
                        '(?=.*?instalado)((?!pre(-| )).)', # instalado, exceto quando tem pre- (pré-instalado)
                        '(?=.*?instalacao)((?!para ).)', # instalacao, exceto quanto tem para (expressão (suporte para instalação) )
                        'itinerario',
                        'locacao',
                        'mao de obra',
                        'mao-de-obra',
                        '(?=.*?mensa(l |is ))((?!ciclo( |s )).)', # mensal, exceto quando tem ciclo (impressoras ciclo mensal)
                        'serv( |\.|ic)',
                        'transporte esc(\.|ola)',
                        'vale transp',
                        'dedetizacao',
                        'desinsetizacao',
                        'desratizacao',
                        'monitoramento',
                        'obra(|s)',
                        'rastreamento',
                        'reforma',
                        'show',
                        'vaga( |s)']

    is_product = False
    is_service = True

    #is_compras = (item['TP_OBJETO'] in ('OSE','OUS','CSE','COM'))
    is_compras = (item['TP_OBJETO'] in ('CSE','COM'))

    if is_compras:
        is_product = True

        #Vai procurar as palavras que identificam serviços apenas nas 3 primeiras palavras
        s_item = str(item['DS_ITEM']).lower().encode('utf-8').decode('utf-8').lower()
        s_item = normalize('NFKD', s_item).encode('ASCII','ignore').decode('ASCII')

        #tokens = s_item.split(' ')
        #s_item = ' '.join(tokens[0:3])

        #Montando o regex das palavras que identificam serviços
        #incluindo a clausula "iniciando por" ou "espaço+"  => (^|\W)
        sub_inicio='(^)' + '|(^)'.join(WORD_SERVICE_INICIO)
        sub_meio='(^|\W)' + '|(^|\W)'.join(WORD_SERVICE_MEIO)

        is_service = bool(re.search(sub_inicio + '|' + sub_meio, s_item))

    return (is_product and not is_service)
