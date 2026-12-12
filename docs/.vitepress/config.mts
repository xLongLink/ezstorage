import { defineConfig } from 'vitepress';
import { createRequire } from 'node:module';

const katex = createRequire(import.meta.url)('@vscode/markdown-it-katex').default;

export default defineConfig({
    title: 'EZstorages',
    description: 'Record payments and track balances in Python.',
    srcDir: 'src',
    lastUpdated: true,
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
        editLink: {
            pattern: 'https://github.com/xLongLink/ezstorage/edit/main/docs/src/:path',
            text: 'Edit this page on GitHub'
        },
        lastUpdated: {
            text: 'Last updated',
            formatOptions: { dateStyle: 'medium' }
        },
        sidebarMenuLabel: 'Browse docs',
        sidebar: [
            { text: 'Start here', items: [
                { text: 'Overview', link: '/' },
                { text: 'Accounting basics', link: '/guide' },
                { text: 'First Python example', link: '/getting-started' }
            ] },
            { text: 'Transactions', items: [
                { text: 'Ledgers and accounts', link: '/ledger' },
                { text: 'Transfers and journals', link: '/posting' }
            ] },
            { text: 'Reports', items: [
                { text: 'Balances and activity', link: '/reports' },
                { text: 'Financial statements', link: '/statements' },
                { text: 'Console output', link: '/console' }
            ] },
            { text: 'Advanced', collapsed: true, items: [
                { text: 'Tax, depreciation and currency', link: '/calculations' },
                { text: 'Database setup', link: '/database' }
            ] },
            { text: 'Reference', items: [
                { text: 'Glossary', link: '/glossary' },
                { text: 'API reference', link: '/api' }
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
