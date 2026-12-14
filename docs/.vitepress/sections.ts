import { ArrowLeftRight, BookOpen, CalendarCheck, CodeXml, Database, FileChartColumn, Layers, Terminal, Wallet } from '@lucide/vue';

export const sections = [
    {
        text: 'Getting Started',
        icon: Terminal,
        description: 'Install EZstorages, record a sale and check the cash balance.',
        items: [
            { text: 'Introduction', link: '/introduction', icon: BookOpen },
            { text: 'Quickstart', link: '/start', icon: Terminal }
        ]
    },
    {
        text: 'Accounting principles',
        icon: BookOpen,
        description: 'Follow debits and credits from a journal entry to a trial balance.',
        items: [
            { text: 'Books and accounts', link: '/books', icon: BookOpen },
            { text: 'Exact amounts', link: '/amounts', icon: Wallet },
            { text: 'Balanced postings', link: '/postings', icon: ArrowLeftRight },
            { text: 'Balances and reports', link: '/reports', icon: FileChartColumn },
            { text: 'Closing and corrections', link: '/history', icon: CalendarCheck }
        ]
    },
    {
        text: 'Using EZstorages',
        icon: Layers,
        description: 'Save payments with their entries, handle retries and extend records.',
        items: [
            { text: 'Application integration', link: '/integration', icon: Layers },
            { text: 'Extend records', link: '/extensions', icon: Database },
            { text: 'Python API', link: '/api', icon: CodeXml },
            { text: 'Architecture', link: '/architecture', icon: Layers },
            { text: 'Databases', link: '/databases', icon: Database }
        ]
    }
];

export const features = sections.map(({ text, icon, description, items }) => ({
    text, icon, description, link: items[0].link
}));
