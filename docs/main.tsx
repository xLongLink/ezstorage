import { createRoot } from 'react-dom/client';
import { CodeBlock, createPages, DocsLayout, Documentation, type DocumentModule } from '@xlonglink/core/docs';
import '@xlonglink/core/styles.css';
import { DiagramBlock } from './mermaid';
import { Background } from './background';
import './style.css';

const base = import.meta.env.BASE_URL;
type Guide = { title: string; description: string };
const files = import.meta.glob<DocumentModule & { frontmatter: { guide?: Guide } }>('./*.md', {
    base: './src', eager: true
});
const pages = createPages(files, base);
const pathname = location.pathname.replace(/(?:index)?\.html$/, '');
const layout = {
    pages,
    home: { href: base, title: 'EZStorages' },
    github: 'https://github.com/xLongLink/ezstorage',
    logo: <img src={`${base}mark.svg`} alt="" />
};

createRoot(document.getElementById('root')!).render(
    pathname === base ? (
        <DocsLayout {...layout}>
            <Background />
            <main className="overview">
                <h1>EZ<span>Storages</span></h1>
                <p>A double-entry accounting engine written in Python.</p>
                <CodeBlock><code>pip install ezstorages</code></CodeBlock>
                <nav aria-label="Guides">
                    {pages.map(({ source, url }) => {
                        const { guide } = files[`./${source}`].frontmatter;
                        return guide && <a key={url} href={url}>
                            <strong>{guide.title}</strong>
                            {guide.description}
                        </a>;
                    })}
                </nav>
            </main>
        </DocsLayout>
    ) : (
        <Documentation {...layout} pathname={pathname} components={{ pre: DiagramBlock }} />
    )
);
