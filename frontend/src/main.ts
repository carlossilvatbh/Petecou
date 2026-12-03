import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

import './styles/tokens.css'
import './styles/typography.css'
import './styles/materials.css'
import './styles/transitions.css'
import './styles/base.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
