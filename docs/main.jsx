import { useState } from 'react';
import { Moon, Sun } from 'lucide-react';
import { createRoot } from 'react-dom/client';
import { createPages, Documentation } from '@xlonglink/core/docs';
import '@xlonglink/core/styles.css';
import { LandingPage } from './src/index.jsx';
import './style.css';

const base = import.meta.env.BASE_URL;
const files = import.meta.glob('./**/*.{md,mdx}', { base: './src', eager: true });
const pages = createPages(files, base);
const pathname = location.pathname.replace(/\/index\.html$/, '/');
const site = {
    variant: 'library',
    pages,
    home: { href: base, title: 'EZStorages' },
    github: 'https://github.com/xLongLink/ezstorage',
    logo: <img src={`${base}mark.svg`} alt="" />
};

/** Use the system preference until the reader chooses a theme. */
function initialTheme() {
    try {
        const saved = localStorage.getItem('ll-theme');
        if (saved === 'light' || saved === 'dark') return saved;
    } catch {
        // Storage can be disabled.
    }
    return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

/** Share the theme switcher across the page. */
function App() {
    const [theme, setTheme] = useState(initialTheme);
    const next = theme === 'dark' ? 'light' : 'dark';

    function toggleTheme() {
        setTheme(next);
        try {
            localStorage.setItem('ll-theme', next);
        } catch {
            // Keep the selection in memory.
        }
    }

    const headerActions = (
        <button type="button" aria-label={`Switch to ${next} theme`} onClick={toggleTheme}>
            {next === 'dark' ? <Moon /> : <Sun />}
        </button>
    );
    const layout = { ...site, className: theme, headerActions };
    return pathname === base
        ? <LandingPage {...layout} />
        : <Documentation {...layout} pathname={pathname} />;
}

createRoot(document.getElementById('root')).render(<App />);
