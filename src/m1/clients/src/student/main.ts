/** 学生端 Vue 入口，装配阅读主题和共用页面所需的学生控件。 */
import { createApp } from 'vue';
import '../shared/styles/base.css';
import './learning-theme.css';
import App from './App.vue';

import { Button as Action } from './components/ui/button';
import Choice from './components/ui/ReadingSelect.vue';
import Disclosure from './components/ui/ReadingDisclosure.vue';
import { clientControls } from '../shared/ui/clientControls';

createApp(App).provide(clientControls, { Action, Choice, Disclosure }).mount('#app');
