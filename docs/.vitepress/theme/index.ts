import DefaultTheme from 'vitepress/theme-without-fonts';
import type { Theme } from 'vitepress';
import Concept from './Concept.vue';
import Equation from './Equation.vue';
import Flow from './Flow.vue';
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import 'katex/dist/katex.min.css';
import './style.css';

export default {
    extends: DefaultTheme,
    enhanceApp({ app }) {
        app.component('Concept', Concept);
        app.component('Equation', Equation);
        app.component('Flow', Flow);
    }
} satisfies Theme;
