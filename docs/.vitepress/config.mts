import { defineConfig } from 'vitepress';
import { createRequire } from 'node:module';
import { CodeXml, House, type LucideIcon } from '@lucide/vue';
import { sectors } from './accounts';
import { h } from 'vue';
import { renderToString } from 'vue/server-renderer';

const katex = createRequire(import.meta.url)('@vscode/markdown-it-katex').default;

async function sidebarLink(text: string, link: string, icon: LucideIcon) {
    const svg = await renderToString(h(icon, { size: 16, strokeWidth: 1.75, 'aria-hidden': 'true' }));
    return { text: svg + text, link, docFooterText: text };
}

const items = await Promise.all(sectors.map(({ text, link, icon }) => sidebarLink(text, link, icon)));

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
            await sidebarLink('Overview', '/', House),
            { text: 'Accounting', items },
            { text: 'Developer guide', items: [await sidebarLink('API', '/api', CodeXml)] }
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
        aside: false
    }
});
