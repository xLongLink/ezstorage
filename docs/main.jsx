import { createRoot } from 'react-dom/client';
import { createPages, Documentation } from '@xlonglink/core/docs';
import '@xlonglink/core/styles.css';
import { LandingPage } from './src/index.jsx';
import './style.css';

const base = import.meta.env.BASE_URL;
const files = import.meta.glob('./**/*.{md,mdx}', { base: './src', eager: true });
const pages = createPages(files, base);
const pathname = location.pathname.replace(/\/index\.html$/, '/');
const layout = {
    variant: 'library',
    pages,
    home: { href: base, title: 'EZStorages' },
    github: 'https://github.com/xLongLink/ezstorage',
    logo: <img src={`${base}mark.svg`} alt="" />
};

createRoot(document.getElementById('root')).render(
    pathname === base ? <LandingPage {...layout} /> : <Documentation {...layout} pathname={pathname} />
);
