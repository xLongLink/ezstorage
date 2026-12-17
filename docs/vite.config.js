import { readdir } from 'node:fs/promises';
import tailwindcss from '@tailwindcss/vite';
import { fumadocsMdx } from 'fumadocs-mdx/vite';

export default {
    base: '/ezstorage/',
    publicDir: 'src/public',
    plugins: [
        tailwindcss(),
        fumadocsMdx({
            globalOptions: { mdxOptions: { rehypeCodeOptions: { addLanguageClass: true } } }
        }),
        {
            name: 'static-guide-urls',
            apply: 'build',
            enforce: 'post',
            async generateBundle(_, bundle) {
                const source = bundle['index.html'].source;
                for (const file of await readdir('src')) {
                    if (!file.endsWith('.md')) continue;
                    const slug = file.slice(0, -3);
                    for (const fileName of [`${slug}.html`, `${slug}/index.html`]) {
                        this.emitFile({ type: 'asset', fileName, source });
                    }
                }
            }
        }
    ]
};
