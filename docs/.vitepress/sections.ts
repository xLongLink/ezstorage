import { ArrowLeftRight, BookOpen, CalendarCheck, CodeXml, FileChartColumn, Plug, Wallet } from '@lucide/vue';

export const sections = [
    {
        text: 'Core principles',
        items: [
            {
                text: 'Books and accounts', link: '/books', icon: BookOpen,
                description: 'Define one set of books and choose its accounts.'
            },
            {
                text: 'Exact amounts', link: '/amounts', icon: Wallet,
                description: 'Use decimal inputs and preserve exact minor units.'
            },
            {
                text: 'Balanced postings', link: '/postings', icon: ArrowLeftRight,
                description: 'Record transfers and compound journal entries.'
            },
            {
                text: 'Balances and reports', link: '/reports', icon: FileChartColumn,
                description: 'Read movements, closing balances and statements.'
            },
            {
                text: 'Retries and corrections', link: '/history', icon: CalendarCheck,
                description: 'Retry safely, lock periods and reverse mistakes without erasing history.'
            }
        ]
    },
    {
        text: 'Development',
        items: [
            { text: 'Python API', link: '/api', icon: CodeXml },
            {
                text: 'Host integration', link: '/integration', icon: Plug,
                description: 'Save journal entries in your application’s database transaction.'
            }
        ]
    }
];

export const features = sections.flatMap(section => section.items).filter(item => 'description' in item);
