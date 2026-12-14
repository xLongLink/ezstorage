import { defineConfig } from 'vitepress';
import preset, { sidebar, type ThemeConfig } from 'vitetheme/config';
import { sections } from './sections';

export default defineConfig<ThemeConfig>({
    extends: preset,
    title: 'EZstorages',
    description: 'A double-entry accounting engine for Python applications.',
    srcDir: 'src',
    lastUpdated: true,
    base: '/ezstorage/',
    vite: {
        optimizeDeps: { include: ['mermaid'] }
    },
    head: [['link', { rel: 'icon', href: '/ezstorage/mark.svg' }]],
    themeConfig: {
        accent: 'Blue',
        logo: '/mark.svg',
        socialLinks: [{ icon: 'github', link: 'https://github.com/xLongLink/ezstorage' }],
        editLink: {
            pattern: 'https://github.com/xLongLink/ezstorage/edit/main/docs/src/:path',
            text: 'Edit this page on GitHub'
        },
        sidebar: await sidebar(sections)
    }
});
