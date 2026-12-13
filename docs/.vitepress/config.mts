import { defineConfig } from 'vitepress';
import preset, { sidebarLink } from 'vitetheme/config';
import { sections } from './sections';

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
