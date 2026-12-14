import { stat } from 'node:fs/promises';
import { join } from 'node:path';
import { defineConfig } from 'vitepress';
import preset, { sidebar, type ThemeConfig } from 'vitetheme/config';
import { sections } from './sections';

export default defineConfig<ThemeConfig>({
    extends: preset,
    title: 'EZstorages',
    description: 'A double-entry accounting engine for Python applications.',
    srcDir: 'src',
    lastUpdated: true,
    async transformPageData(page, { siteConfig }) {
        if (!page.lastUpdated && page.frontmatter.lastUpdated !== false) {
            const file = await stat(join(siteConfig.srcDir, page.filePath));
            page.lastUpdated = file.mtimeMs;
        }
    },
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
