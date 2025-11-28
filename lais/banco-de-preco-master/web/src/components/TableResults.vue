<template>
    <div class="table-results">
        <div v-if="has_items" class="row top-infos">
            <div class="col-md-8">
                <div v-if="show_checked_item">
                    <span v-if="checked_item_index.length > 1">
                        Remover os <strong>{{checked_item_index.length}} items</strong> selecionados do resultado
                    </span>
                    <span v-if="checked_item_index.length == 1">
                        Remover o item selecionado do resultado
                    </span>
                    <a href="#" class="btn btn-primary btn-sm" @click="excludeItems">filtrar</a>
                </div>
            </div>
            <div v-if="consolidated_stats" class="col-md-4">
                <a href="#" @click="toogle_panel_stats" v-if="consolidated_stats.median" class="float-right text-dark">
                    <font-awesome-icon v-bind:icon="detail_stats"/> detalhes
                </a>
                <span class="float-right" v-if="consolidated_stats.median"><strong>Mediana Saneada:  {{ consolidated_stats.median.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}) }}</strong> &nbsp;&nbsp;</span>
            </div>
        </div>

        <div v-if="show_stats_panel" class="row top-stats">
            <table class="table">
                <tbody>
                    <tr>
                        <td>
                            <ul class="list-group">
                                <li class="list-group-item">
                                    <strong><font-awesome-icon icon="chart-bar"/> Original</strong>
                                </li>
                                <li class="list-group-item">
                                    <strong>Quantidade Itens:</strong>
                                    {{original_stats.count}}
                                </li>
                                <li class="list-group-item">
                                    <strong>Indice de coesão:</strong>
                                    {{original_stats.search_cohesion_index.toFixed(3)}}
                                </li>
                                <li v-if="original_stats.mean" class="list-group-item">
                                    <strong>Média:</strong>
                                    {{original_stats.mean.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}) }}
                                </li>
                                <li v-if="original_stats.median" class="list-group-item">
                                    <strong>Mediana:</strong>
                                    {{original_stats.median.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}) }}
                                </li>
                                <li class="list-group-item">
                                    <strong>Desvio Padrão:</strong>
                                    {{original_stats.stddev.toLocaleString('pt-BR', {style: 'currency', currency: 'BRL', minimumFractionDigits: 4, maximumFractionDigits: 4}) }}
                                </li>
                                <li class="list-group-item">
                                    <strong>Coeficiente de Variação:</strong>
                                    {{original_stats.variation_coefficient.toFixed(0)}} %
                                </li>
                            </ul>
                        </td>
                        <td>
                            <ul class="list-group">
                                <li class="list-group-item">
                                    <strong><font-awesome-icon icon="chart-bar"/> Saneada</strong>
                                </li>
                                <li class="list-group-item">
                                    <strong>Quantidade Itens:</strong>
                                    {{consolidated_stats.count}}
                                </li>
                                <li class="list-group-item">
                                    <strong>Indice de coesão:</strong>
                                    {{consolidated_stats.search_cohesion_index.toFixed(3)}}
                                </li>
                                <li v-if="consolidated_stats.mean" class="list-group-item">
                                    <strong>Média:</strong>
                                    {{ consolidated_stats.mean.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}) }}
                                </li>
                                <li v-if="consolidated_stats.median" class="list-group-item">
                                    <strong>Mediana:</strong>
                                    {{ consolidated_stats.median.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}) }}
                                </li>
                                <li class="list-group-item">
                                    <strong>Desvio Padrão:</strong>
                                    {{consolidated_stats.stddev.toLocaleString('pt-BR', {style: 'currency', currency: 'BRL', minimumFractionDigits: 4, maximumFractionDigits: 4}) }}
                                </li>
                                <li class="list-group-item">
                                    <strong>Coeficiente de Variação:</strong>
                                    {{consolidated_stats.variation_coefficient.toFixed(0)}} %
                                </li>
                            </ul>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>

        <div v-if="items">
            <div v-if="!items.length">
                <div class="container">
                    <div class="well">
                        <p><strong>Não foram encontrados</strong> produtos em que a descrição se encaixe ou não há registros suficientes para gerar média de preço considerando a unidade de medida e as datas.</p>
                        <p>Se estiver entrando com a descrição, tente especificar melhor o item, incluindo números e unidades (exemplo: 'paracetamol 750 mg' ao invés de 'paracetamol').</p>
                        <p>Para ver quais os prováveis itens mais próximos da descrição, reduza o coeficiênte de dispersão.</p>
                    </div>
                </div>
            </div>

            <div v-if="items.length">
                <div class="items-table table-responsive">
                    <table class="table table-bordered table-striped table-hover">
                    <thead>
                        <tr>
                            <th v-if="items.length > 0"></th>
                            <th @click="sort('indexItem')" class="clickable">Índice</th>
                            <th @click="sort('itemDesc')" class="clickable">Descrição Item</th>
                            <th @click="sort('itemUnit')" class="clickable">Unidade</th>
                            <th @click="sort('itemsQuantity')" class="clickable">Qtde. Itens</th>
                            <th>Preço</th>
                            <th @click="sort('regionGeo')" class="clickable">Município</th>
                            <th @click="sort('nameAgencyLicitation')" class="clickable">Jurisicionado</th>
                            <th @click="sort('idLicitation')" class="clickable">ID Licitação</th>
                            <th @click="sort('modalityLicitation')" class="clickable">Modalidade</th>
                            <th @click="sort('numberLicitation')" class="clickable">Nr. Licitação</th>
                            <th @click="sort('yearLicitation')" class="clickable">Ano</th>
                            <th>Abertura</th>
                            <th @click="sort('token_set_ratio')" class="clickable">Sim.</th>
                            <th @click="sort('distCol')" class="clickable">distCol</th>
                            <th @click="sort('SIMS')" class="clickable">SIMS</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="(item, index) in sortedItems" :key="index">
                            <td v-if="items.length > 0">
                                <input type="checkbox" :value="item.indexItem" :id="item.indexItem" @change="selectedItems($event)" v-model="checked_item_index">
                            </td>
                            <td>{{ item.indexItem }}</td>
                            <td>{{ item.itemDesc }}</td>
                            <td>{{ item.itemUnit }}</td>
                            <td>{{ item.itemsQuantity }}</td>
                            <td>{{ item.itemPrice.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}) }}</td>
                            <td>{{ item.regionGeo }}</td>
                            <td>{{ item.nameAgencyLicitation }}</td>
                            <td>{{ item.idLicitation }}</td>
                            <td>{{ item.modalityLicitation }}</td>
                            <td>{{ item.numberLicitation }}</td>
                            <td>{{ item.yearLicitation }}</td>
                            <td>{{ item.openingDateLicitation }}</td>
                            <td>{{ item.token_set_ratio.toLocaleString('pt-BR', {style: 'decimal', minimumFractionDigits: 0, maximumFractionDigits: 0}) }}</td>
                            <td>{{ item.distCol.toLocaleString('pt-BR', {style: 'decimal', minimumFractionDigits: 4, maximumFractionDigits: 4}) }}</td>
                            <td>{{ item.SIMS }}</td>
                        </tr>
                    </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</template>

<script>
    export default {
        name: "table-results",
        props: {
            submitExcludeItems: { type: Function },
            original_stats: { type: Object },
            consolidated_stats: { type: Object },
            items: { type: Array }
        },
        data: () => ({
            checked_item_index: [],
            items_remove: "",
            search_item: null,
            stats_panel: false,
            current_sort:'token_set_ratio',
            current_sort_dir:'desc'
        }),
        methods: {
            excludeItems() {
                this.submitExcludeItems(this.items_remove);
            },
            selectedItems(e) {
                e.preventDefault();
                this.items_remove = this.checked_item_index.join(',');
            },
            toogle_panel_stats(){
                this.stats_panel = !this.stats_panel;
            },
            sort(s) {
                //if s == current sort, reverse
                if(s === this.current_sort) {
                    this.current_sort_dir = this.current_sort_dir==='asc'?'desc':'asc';
                }
                this.current_sort = s;
            }
        },
        watch: {
            items: {
                handler: function (values, oldvalues) {
                    if(values == null) {
                        this.checked_item_index = [];
                        this.items_remove = "";
                    }
                }
            }
        },
        computed: {
            show_checked_item() {
                return this.checked_item_index.length && this.items
            },
            has_items(){
                return this.items && this.items.length
            },
            show_stats_panel() {
                return (this.stats_panel && this.original_stats && this.consolidated_stats);
            },
            detail_stats() {
                return (this.stats_panel ? "caret-up" : "caret-down");
            },
            sortedItems() {
                return this.items.sort((a,b) => {
                    let modifier = 1;
                    if(this.current_sort_dir === 'desc') modifier = -1;
                    if(a[this.current_sort] < b[this.current_sort]) return -1 * modifier;
                    if(a[this.current_sort] > b[this.current_sort]) return 1 * modifier;
                    return 0;
                });
            }
        }
    }
</script>

<style scoped>
    .table-results {
        width: 100%;
    }

    .items-table {
        background: #ffffff;
        width: 100%;
    }

    .items-table th.clickable {
        cursor: pointer;
    }

    .well {
        background: #ffffff;
        padding: 40px;
        margin: 25px;
        border: 1px solid #DFDFDF;
        border-radius: 5px;
    }

    .top-infos {
        border-top: 1px solid #DFDFDF;
        padding: 10px;
        background: #ffffff;
    }

    .top-stats {
        padding: 10px;
        background: #ffffff
    }

    .table-results table th {
        background-color: #686a6d;
        color: #ffffff;
    }
</style>
