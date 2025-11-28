import '../src/styles/index.css';
import 'bootstrap';

import Vue from 'vue';
import App from './App.vue';
import router from './router';

// axios
import axios from 'axios';
import VueAxios from 'vue-axios';

Vue.use(VueAxios, axios);
Vue.config.productionTip = false;

// font awesome
import { library } from '@fortawesome/fontawesome-svg-core'
import { faQuestionCircle, faCaretDown, faCaretUp, faChartBar, faFileDownload, faTimesCircle} from '@fortawesome/free-solid-svg-icons'
import { FontAwesomeIcon } from '@fortawesome/vue-fontawesome'

library.add([faQuestionCircle, faCaretDown, faCaretUp, faChartBar, faFileDownload, faTimesCircle]);
Vue.component('font-awesome-icon', FontAwesomeIcon);

// loads jquery, boostrap and initialize bootrap custom calls
window.$ = window.jQuery = require('jquery');
require('bootstrap');
require('./services/bootstrap_loads');

// masks
import VueTheMask from 'vue-the-mask';
Vue.use(VueTheMask);

// progress bar
import VueProgressBar from 'vue-progressbar';

const options = {
    color: '#E8CA50',
    failedColor: '#B65F2A',
    thickness: '8px',
    transition: {
        speed: '0.2s',
        opacity: '0.6s',
        termination: 300
    },
    autoRevert: true,
    location: 'top',
    inverse: false
}
  
Vue.use(VueProgressBar, options);

import Loading from 'vue-loading-overlay';
import 'vue-loading-overlay/dist/vue-loading.css';
Vue.use(Loading);

// custom components
import TopBar from '../src/components/TopBar.vue';
import TableResults from '../src/components/TableResults.vue';
import ItemsXlsx from '../src/components/ItemsXlsx.vue';

Vue.component('top-bar', TopBar);
Vue.component('table-result', TableResults);
Vue.component('items-xlsx', ItemsXlsx);

export default new Vue({
    el: '#app',
    router,
    template: '<App/>',
    components: { App }
});
