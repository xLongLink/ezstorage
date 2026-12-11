import { defineConfig } from 'vitepress';

export default defineConfig({
    title: 'ezstorage',
    description: 'An embeddable asynchronous double-entry accounting engine for Python.',
    srcDir: 'src',
    base: '/ezstorage/',
    themeConfig: {
        nav: [
            { text: 'Guide', link: '/getting-started' },
            { text: 'API', link: '/api' }
        ],
        sidebar: [
            { text: 'Overview', link: '/' },
            { text: 'Getting started', link: '/getting-started' },
            { text: 'Posting journals', link: '/posting' },
            { text: 'Reports', link: '/reports' },
            { text: 'API reference', link: '/api' },
            { text: 'Database and migrations', link: '/database' }
        ],
        socialLinks: [{ icon: 'github', link: 'https://github.com/xLongLink/ezstorage' }],
        search: { provider: 'local' },
        outline: [2, 3]
    }
});
