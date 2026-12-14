import { ArrowLeftRight, BookOpen, CalendarCheck, CodeXml, Database, FileChartColumn, Layers, Terminal, Wallet } from '@lucide/vue';

export const sections = [
    {
        text: 'Getting started',
        items: [
            {
                text: 'Quickstart', link: '/start', icon: Terminal,
                description: 'Install a driver and record a payment in a standalone Python project.'
            }
        ]
    },
    {
        text: 'Accounting principles',
        items: [
            { text: 'Books and accounts', link: '/books', icon: BookOpen },
            { text: 'Exact amounts', link: '/amounts', icon: Wallet },
            {
                text: 'Balanced postings', link: '/postings', icon: ArrowLeftRight,
                description: 'Record transfers and compound journal entries.'
            },
            {
                text: 'Balances and reports', link: '/reports', icon: FileChartColumn,
                description: 'Distinguish period movements from closing balances.'
            },
            { text: 'Closing and corrections', link: '/history', icon: CalendarCheck }
        ]
    },
    {
        text: 'Databases',
        items: [
            { text: 'SQLite', link: '/sqlite', icon: Database },
            { text: 'PostgreSQL', link: '/postgresql', icon: Database }
        ]
    },
    {
        text: 'Developer guide',
        items: [
            { text: 'Deposit to reversal in Python', link: '/walkthrough', icon: Terminal },
            {
                text: 'How the engine works', link: '/architecture', icon: Layers,
                description: 'Trace a journal request through validation, storage and commit.'
            },
            { text: 'Python API', link: '/api', icon: CodeXml }
        ]
    }
];

export const features = sections.flatMap(section => section.items).filter(item => 'description' in item);
