import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'

import PrimeVue from 'primevue/config'
import { definePreset } from '@primevue/themes'
import Aura from '@primevue/themes/aura'
import ToastService from 'primevue/toastservice'
import ConfirmationService from 'primevue/confirmationservice'

import './styles/main.css'

const LunchTrackPreset = definePreset(Aura, {
  semantic: {
    primary: {
      50: '#EAF1EE',
      100: '#CFE0D9',
      200: '#A3C4B7',
      300: '#71A391',
      400: '#45826D',
      500: '#25634F',
      600: '#163E32',
      700: '#123329',
      800: '#0E2820',
      900: '#0A1E18',
      950: '#06120E',
    },
    colorScheme: {
      light: {
        primary: {
          color: '{primary.600}',
          contrastColor: '#FFFFFF',
          hoverColor: '{primary.700}',
          activeColor: '{primary.800}',
        },
        highlight: {
          background: '{primary.50}',
          focusBackground: '{primary.100}',
          color: '{primary.700}',
          focusColor: '{primary.800}',
        },
        surface: {
          0: '#ffffff',
          50: '#FAF9F6',
          100: '#F2F0EA',
          200: '#E5E2DA',
          300: '#CFCAC0',
          400: '#9C978E',
          500: '#6C6961',
          600: '#4D4B45',
          700: '#363531',
          800: '#232320',
          900: '#171816',
          950: '#0F100E',
        },
      },
    },
  },
})

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(PrimeVue, {
  theme: {
    preset: LunchTrackPreset,
    options: {
      darkModeSelector: '.app-dark',
      cssLayer: {
        name: 'primevue',
        order: 'primevue',
      },
    },
  },
})
app.use(ToastService)
app.use(ConfirmationService)

app.mount('#app')
