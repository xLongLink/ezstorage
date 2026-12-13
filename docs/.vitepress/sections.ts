import { ArrowLeftRight, BookOpen, CalendarCheck, CodeXml, FileChartColumn, Plug, Wallet } from '@lucide/vue';

export const sections = [
    {
        text: 'Core principles',
        items: [
            { text: 'Books and accounts', link: '/books', icon: BookOpen },
            { text: 'Exact amounts', link: '/amounts', icon: Wallet },
            { text: 'Balanced postings', link: '/postings', icon: ArrowLeftRight },
            { text: 'Balances and reports', link: '/reports', icon: FileChartColumn },
            { text: 'Retries and corrections', link: '/history', icon: CalendarCheck }
        ]
    },
    {
        text: 'Development',
        items: [
            { text: 'Python API', link: '/api', icon: CodeXml },
            { text: 'Host integration', link: '/integration', icon: Plug }
        ]
    }
];
