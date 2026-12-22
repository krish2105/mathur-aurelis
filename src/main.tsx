import { createRoot } from 'react-dom/client'
import '@fontsource/marcellus/latin-400.css'
import '@fontsource-variable/hanken-grotesk/wght.css'
import './styles/base.css'
import { App } from './app/App'

createRoot(document.getElementById('root')!).render(<App />)
