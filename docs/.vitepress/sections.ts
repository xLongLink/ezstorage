import { ArrowLeftRight, BookOpen, Compass, Database, GitBranch, Layers, Notebook, Plug, Terminal } from '@lucide/vue';

export const sections = [
    {
        text: 'Getting started',
        icon: Terminal,
        description: 'Learn what a ledger does and why your application might need one.',
        items: [{ text: 'Introduction', link: '/introduction', icon: Compass }]
    },
    {
        text: 'Accounting fundamentals',
        icon: BookOpen,
        description: 'Record payments and expenses, correct mistakes and check balances.',
        items: [
            { text: 'Ledger and accounts', link: '/books', icon: BookOpen },
            { text: 'Journal entries', link: '/postings', icon: ArrowLeftRight },
            { text: 'Balances and periods', link: '/ledger', icon: Notebook }
        ]
    },
    {
        text: 'Application development',
        icon: Layers,
        description: 'Save payments and ledger entries together in SQLite or PostgreSQL.',
        items: [
            { text: 'Application integration', link: '/integration', icon: Plug },
            { text: 'Sync vs Async', link: '/sync-vs-async', icon: GitBranch },
            { text: 'Databases', link: '/databases', icon: Database }
        ]
    }
];

export const features = sections.map(({ text, icon, description, items }) => ({
    text, icon, description, link: items[0].link
}));
