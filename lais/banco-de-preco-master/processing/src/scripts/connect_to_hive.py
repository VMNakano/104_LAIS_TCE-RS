#!/opt/conda/bin/ipython3

# Test connection to Hive

import os
import pandas as pd

from impala.dbapi import connect

TCE_HIVE_HOSTNAME = os.environ.get('TCE_HIVE_HOSTNAME')
TCE_HIVE_PORT = int(os.environ.get('TCE_HIVE_PORT'))
TCE_HIVE_USERNAME = os.environ.get('TCE_HIVE_USERNAME')
TCE_HIVE_PASSWORD = os.environ.get('TCE_HIVE_PASSWORD')
TCE_HIVE_DATABASE = os.environ.get('TCE_HIVE_DATABASE')

if __name__ == '__main__':
    if TCE_HIVE_HOSTNAME is None:
        raise ValueError("Unable to find TCE_HIVE_HOSTNAME env variable. Please check your .env file.")

    print("Connecting to Hive")
    # check if is simulated environment
    if TCE_HIVE_HOSTNAME == 'hive-server':
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT, auth_mechanism='PLAIN')
    else:
        conn = connect(host=str(TCE_HIVE_HOSTNAME), port=TCE_HIVE_PORT)

    # Validacao de conexao
    # Aqui alguns testes para validacao da conexao
    print("Selecting sample to Pandas")
    dataframe = pd.read_sql("SELECT * FROM sandbox_dsb.datatable limit 2", conn)

    print(dataframe)
