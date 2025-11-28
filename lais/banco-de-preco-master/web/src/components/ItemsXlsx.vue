<template>
  <a href="#" v-on:click="onexport" class="text-dark">
      <font-awesome-icon icon="file-download"/>  download resultado&nbsp;&nbsp;
  </a>
</template>

<script>
  import XLSX from 'xlsx';
  import moment from 'moment';

  export default {
    name: "items-xlsx",
    props: { 
      original_stats: { type: Object },
      consolidated_stats: { type: Object },
      items: { type: Array }
    },
    methods: {
      onexport () {
        var itemWS = XLSX.utils.json_to_sheet(this.formattedItems())
        var statsConsolidatedWS = XLSX.utils.json_to_sheet(this.formattedStats(this.consolidated_stats))
        var statsOriginalWS = XLSX.utils.json_to_sheet(this.formattedStats(this.original_stats))

        // A workbook is the name given to an Excel file
        var wb = XLSX.utils.book_new()

        // add Worksheet to Workbook
        // Workbook contains one or more worksheets
        XLSX.utils.book_append_sheet(wb, itemWS, 'Resultado Pesquisa');
        XLSX.utils.book_append_sheet(wb, statsConsolidatedWS, 'Mediana - Saneada');   
        XLSX.utils.book_append_sheet(wb, statsOriginalWS, 'Mediana - Original');   

        // export Excel file
        XLSX.writeFile(wb, `${moment().format('DDMMYYYY')}_pesquisa_banco_precos.xlsx`)
      },
      formattedItems() {
        return this.items.map(item => {
          return {
            'Index Item': item.indexItem,
            'Descrição Item': item.itemDesc,
            'Unidade': item.itemUnit,
            'Qtde. Itens': item.itemsQuantity,
            'Preço': item.itemPrice,
            'Região': item.regionGeo,
            'ID Licitação': item.idLicitation,
            'Núm. Licitação': item.numberLicitation,
            'Modalidade': item.modalityLicitation,
            'Orgão': item.nameAgencyLicitation,
            'Abertura': item.openingDateLicitation,
            'Ano': item.yearLicitation,
            'distCol': item.distCol,
          }
        });
      },
      formattedStats(stats) {
        return [{
          'Qtde Itens': stats.count,
          'Média': stats.mean.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}),
          'Mediana': stats.median.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL'}),
          'Desvio Padrão': stats.stddev,
          'CV': stats.variation_coefficient,
        }]
      }
    }
  }
</script>