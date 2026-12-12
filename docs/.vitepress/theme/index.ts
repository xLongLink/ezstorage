import DefaultTheme from 'vitepress/theme';
import type { Theme } from 'vitepress';
import Flow from './Flow.vue';
import 'katex/dist/katex.min.css';
import './style.css';

export default {
    extends: DefaultTheme,
    enhanceApp({ app }) {
        app.component('Flow', Flow);
    }
} satisfies Theme;
