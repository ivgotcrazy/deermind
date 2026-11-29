import { createApp } from 'vue';
import '../shared/styles/base.css';
import 'element-plus/dist/index.css';
import './admin-theme.css';
import './editor.css';
import App from './App.vue';

import { ElButton as Action, ElSelect as Choice } from 'element-plus';
import Disclosure from './components/AdminDisclosure.vue';
import { clientControls } from '../shared/ui/clientControls';

createApp(App).provide(clientControls, { Action, Choice, Disclosure }).mount('#app');
