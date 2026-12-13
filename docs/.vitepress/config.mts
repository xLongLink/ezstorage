import { defineConfig } from 'vitepress';
import preset from 'vitetheme/config';
import { sections } from './sections';
import { h } from 'vue';
import { renderToString } from 'vue/server-renderer';

async function sidebarLink({ text, link, icon }: typeof sections[number]['items'][number]) {
    const svg = await renderToString(h(icon, { size: 16, strokeWidth: 1.75, 'aria-hidden': 'true' }));
    return { text: svg + text, link, docFooterText: text };
}

export default defineConfig({
    extends: preset,
    title: 'EZstorages',
    description: 'A double-entry accounting engine for Python applications.',
    srcDir: 'src',
    lastUpdated: true,
    base: '/ezstorage/',
    head: [['link', { rel: 'icon', href: '/ezstorage/mark.svg' }]],
    themeConfig: {
        logo: '/mark.svg',
        socialLinks: [{ icon: 'github', link: 'https://github.com/xLongLink/ezstorage' }],
        editLink: {
            pattern: 'https://github.com/xLongLink/ezstorage/edit/main/docs/src/:path',
            text: 'Edit this page on GitHub'
        },
        lastUpdated: {
            text: 'Last updated',
            formatOptions: { dateStyle: 'medium' }
        },
        sidebar: await Promise.all(sections.map(async ({ text, items }) => ({
            text,
            items: await Promise.all(items.map(sidebarLink))
        })))
    }
});
