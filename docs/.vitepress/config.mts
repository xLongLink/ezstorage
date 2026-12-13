import { defineConfig } from 'vitepress';
import { createRequire } from 'node:module';
import { sections } from './sections';
import { h } from 'vue';
import { renderToString } from 'vue/server-renderer';

const katex = createRequire(import.meta.url)('@vscode/markdown-it-katex').default;

async function sidebarLink({ text, link, icon }: typeof sections[number]['items'][number]) {
    const svg = await renderToString(h(icon, { size: 16, strokeWidth: 1.75, 'aria-hidden': 'true' }));
    return { text: svg + text, link, docFooterText: text };
}

export default defineConfig({
    title: 'EZstorages',
    description: 'A double-entry accounting engine for Python applications.',
    srcDir: 'src',
    appearance: 'dark',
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
        docFooter: {
            prev: '<span class="vpi-arrow-left" aria-hidden="true"></span>Previous page',
            next: 'Next page<span class="vpi-arrow-right" aria-hidden="true"></span>'
        },
        socialLinks: [{ icon: 'github', link: 'https://github.com/xLongLink/ezstorage' }],
        editLink: {
            pattern: 'https://github.com/xLongLink/ezstorage/edit/main/docs/src/:path',
            text: 'Edit this page on GitHub'
        },
        lastUpdated: {
            text: 'Last updated',
            formatOptions: { dateStyle: 'medium' }
        },
        sidebarMenuLabel: 'Browse docs',
        sidebar: await Promise.all(sections.map(async ({ text, items }) => ({
            text,
            items: await Promise.all(items.map(sidebarLink))
        }))),
        search: {
            provider: 'local',
            options: {
                detailedView: true,
                translations: { button: { buttonText: 'Search docs', buttonAriaLabel: 'Search documentation' } },
                miniSearch: { searchOptions: { prefix: true, fuzzy: 0.15, boost: { title: 5, titles: 2 } } }
            }
        },
        aside: false
    }
});
