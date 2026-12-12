import { defineConfig } from 'vitepress';
import { createRequire } from 'node:module';

const katex = createRequire(import.meta.url)('@vscode/markdown-it-katex').default;

export default defineConfig({
    title: 'EZstorages',
    description: 'An embeddable asynchronous double-entry accounting engine for Python.',
    srcDir: 'src',
    base: '/ezstorage/',
    head: [['link', { rel: 'icon', href: '/ezstorage/mark.svg' }]],
    markdown: {
        config(markdown) {
            markdown.use(katex);
        }
    },
    themeConfig: {
        logo: '/mark.svg',
        aside: false,
        sidebarMenuLabel: 'Browse docs',
        sidebar: [
            { text: 'Start here', items: [
                { text: 'Overview', link: '/' },
                { text: 'Quickstart', link: '/getting-started' },
                { text: 'Accounting basics', link: '/guide' }
            ] },
            { text: 'Transactions', items: [
                { text: 'Ledgers and accounts', link: '/ledger' },
                { text: 'Transfers and journals', link: '/posting' },
                { text: 'Tax, depreciation and FX', link: '/calculations' }
            ] },
            { text: 'Reports', items: [
                { text: 'Balances and activity', link: '/reports' },
                { text: 'Financial statements', link: '/statements' },
                { text: 'Console output', link: '/console' }
            ] },
            { text: 'Reference', items: [
                { text: 'API reference', link: '/api' },
                { text: 'Database and LongLink', link: '/database' },
                { text: 'Glossary', link: '/glossary' }
            ] }
        ],
        socialLinks: [{ icon: 'github', link: 'https://github.com/xLongLink/ezstorage' }],
        search: {
            provider: 'local',
            options: {
                detailedView: true,
                translations: { button: { buttonText: 'Search documentation', buttonAriaLabel: 'Search documentation' } },
                miniSearch: { searchOptions: { prefix: true, fuzzy: 0.15, boost: { title: 5, titles: 2 } } }
            }
        },
        outline: 2
    }
});
