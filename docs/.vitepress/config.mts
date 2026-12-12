import { defineConfig } from 'vitepress';
import { createRequire } from 'node:module';

const katex = createRequire(import.meta.url)('@vscode/markdown-it-katex').default;

export default defineConfig({
    title: 'ezstorage',
    description: 'An embeddable asynchronous double-entry accounting engine for Python.',
    srcDir: 'src',
    base: '/ezstorage/',
    markdown: {
        config(markdown) {
            markdown.use(katex);
        }
    },
    themeConfig: {
        nav: [
            { text: 'Guide', link: '/getting-started' },
            { text: 'Console', link: '/console' },
            { text: 'API', link: '/api' }
        ],
        sidebar: [
            { text: 'Overview', link: '/' },
            { text: 'Getting started', link: '/getting-started' },
            { text: 'Accounting basics', link: '/guide' },
            { text: 'Ledgers and accounts', link: '/ledger' },
            { text: 'Posting journals', link: '/posting' },
            { text: 'Calculations', link: '/calculations' },
            { text: 'Reports', link: '/reports' },
            { text: 'Financial statements', link: '/statements' },
            { text: 'Console', link: '/console' },
            { text: 'API reference', link: '/api' },
            { text: 'Database and migrations', link: '/database' }
        ],
        socialLinks: [{ icon: 'github', link: 'https://github.com/xLongLink/ezstorage' }],
        search: { provider: 'local' },
        outline: [2, 3]
    }
});
