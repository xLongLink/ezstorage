import Vitetheme from 'vitetheme';
import type { Theme } from 'vitepress';
import AccountingPrinciple from './AccountingPrinciple.vue';

export default {
    extends: Vitetheme,
    enhanceApp({ app }) {
        app.component('AccountingPrinciple', AccountingPrinciple);
    }
} satisfies Theme;
