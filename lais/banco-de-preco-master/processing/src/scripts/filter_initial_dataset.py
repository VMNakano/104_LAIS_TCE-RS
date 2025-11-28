#!/opt/conda/bin/ipython3

import zipfile
import argparse

import pandas as pd

from banco_precos.utils.utils import is_product

DEFAULT_ZIPFILE = "/mnt/data/licitacon_2020_01_24.zip"
DEFAULT_OUTPUT = "/mnt/data/licitacon_produtos_filtrados.csv"


def parse_arguments():
    parser = argparse.ArgumentParser(description='Create Initial Dataset')
    parser.add_argument('--zipfile', required=False, default=DEFAULT_ZIPFILE, nargs='?', const=1,
                        type=str, help='Path to zipfile containing Licitacon data')
    parser.add_argument('--output', required=False, default=DEFAULT_OUTPUT, nargs='?', const=1,
                        type=str, help='Path to zipfile containing Licitacon data')

    arguments = vars(parser.parse_args())
    return arguments.get("zipfile"), arguments.get("output")


def log_msg(msg, logger):
    if logger:
        logger.info(msg)
    else:
        print(msg)


def run(zip_filename, output_file, logger=None):
    print("Registering zipfile: %s" % zip_filename)
    zf = zipfile.ZipFile(zip_filename)

    str_cols = ['NATUREZA_DESPESA', 'DS_OBJETO', 'DS_ITEM', 'DS_TP_OBJETO', 'TP_OBJETO',
                'DT_ABERTURA', 'DT_REF_VALOR_ESTIMADO']
    date_cols = ['DT_ABERTURA', 'DT_REF_VALOR_ESTIMADO']

    dtypes = {col: 'str' for col in str_cols}

    log_msg("Opening CSV files within .zip ...", logger)

    df = []
    for year in list(range(2016, 2020 + 1)):
        log_msg("\tOpening %s/%s.csv" % (zip_filename, year), logger)
        df.append(pd.read_csv(zf.open('%s.csv' % year), dtype=dtypes, low_memory=False))

    log_msg("Concatenating all rows", logger)
    df = pd.concat(df)

    log_msg("Parsing date fields", logger)
    for col in date_cols:
        df[col] = pd.to_datetime(df[col], format='%Y-%m-%d', errors='coerce')
    df = df[df['DT_ABERTURA'] >= '2016'].copy()

    log_msg("Number of records: %d" % df.shape[0], logger)
    log_msg("Applying is_product rule", logger)
    df['is_produto'] = df.apply(is_product, axis=1)

    df_produtos = df[df['is_produto']].copy()
    log_msg("Number of records: %d" % df_produtos.shape[0], logger)

    return df_produtos


if __name__ == '__main__':
    zip_filename, output_file = parse_arguments()
    run(zip_filename, output_file)
