import Vitetheme from 'vitetheme';
import DefaultTheme from 'vitepress/theme-without-fonts';
import type { Theme } from 'vitepress';
import AccountingPrinciple from './AccountingPrinciple.vue';
import ChapterIntro from './ChapterIntro.vue';
import './style.css';

export default {
    extends: Vitetheme,
    Layout: DefaultTheme.Layout,
    enhanceApp({ app }) {
        app.component('AccountingPrinciple', AccountingPrinciple);
        app.component('ChapterIntro', ChapterIntro);
    }
} satisfies Theme;
