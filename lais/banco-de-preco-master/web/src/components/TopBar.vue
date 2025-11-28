<template>
    <nav class="navbar navbar-dark bg-dark">
        <router-link to="/" class="navbar-brand">
            <TceLogo /> &nbsp; Pesquisa Banco de Preços
        </router-link>

        <a href="#" class="float-right text-white" data-toggle="modal" data-target=".bd-faq-modal-lg">
            <font-awesome-icon icon="question-circle" /> FAQ
        </a>

        <div class="modal fade bd-faq-modal-lg" tabindex="-1" role="dialog" aria-labelledby="myLargeModalLabel" aria-hidden="true">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Instruções</h5>
                        <button type="button" class="close" data-dismiss="modal" aria-label="Fechar">
                            <span aria-hidden="true">&times;</span>
                        </button>
                    </div>
                    <div class="modal-body">
                        <ol>
                            <li>A consulta é feita pelo texto da descrição do produto e abrange os preços unitários homologados de todas as licitações cadastradas no LicitaCon, conforme filtro aplicado.</li>
                            <li>A descrição aceita texto livre, inclusive com erros.</li>
                            <li>Se deixar unidade de medida em branco, mostra todas os registros existentes. No menu dropdown, mostra as 100 mais comuns.</li>
                            <li>Para itens que possuem unidades de medida muito diferentes, o ideal é primeiro fazer consulta livre, identificar a unidade de medida desejada (COM-comprimido ou CX-caixa, por exemplo), retornar à tela inicial e refazer a consulta somente com a unidade de medida desejada.</li>
                            <li>No cálculo da mediana saneada, retira-se os valores extremos até que o coeficiente de variação seja inferior a 25% (parâmetro padrão, pode ser alterado).</li>
                            <li>São apresentados apenas os registros que geraram a mediana saneada, se quiser ver todos os registros aumente o coeficiente de variação máximo para um valor alto, 100 por exemplo.</li>
                            <li>Parâmetros utilizados para cálculo do preço: mediana, não a média.</li>
                            <li>Datas de início e final podem abranger dados dos últimos 12 meses no LicitaCon.</li>
                            <li>O índice de proximidade representa a proximidade dos itens retornados na busca, quanto menor o valor do índice, melhor.</li>
                            <li>Acesso preferencial pelo Firefox ou Chrome.</li>
                        </ol>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-dismiss="modal">Fechar</button>
                    </div>
                </div>
            </div>
        </div>
    </nav>
</template>

<script>
    import TceLogo from '../assets/logo_tce.svg';

    export default {
        name: "top-bar",
        components: {
            TceLogo
        },
    }
</script>


<style>
    .modal-body ol li {
        margin-bottom: 15px;
        padding: 0 0 0 1em;
    }
</style>
