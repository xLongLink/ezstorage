import { ArrowLeftRight, BookOpen, CalendarCheck, FileChartColumn, ListChecks, NotebookPen, Receipt, Scale, Wallet } from '@lucide/vue';

export const sectors = [
    { text: 'Assets', link: '/assets', icon: Wallet, subtitle: 'Open a ledger, track cash and depreciate equipment.' },
    { text: 'Liabilities and equity', link: '/liabilities-and-equity', icon: Scale, subtitle: 'Distinguish bills and loans from the owner’s capital.' },
    { text: 'Net sales', link: '/sales', icon: NotebookPen, subtitle: 'Split a sale into revenue and VAT, then post an invoice.' },
    { text: 'Cost of sales', link: '/cost-of-materials', icon: Receipt, subtitle: 'Move sold goods out of inventory and find gross profit.' },
    { text: 'Staff costs', link: '/staff-costs', icon: CalendarCheck, subtitle: 'Post gross wages, deductions and take-home pay.' },
    { text: 'Operating expenses', link: '/operating-expenses', icon: ArrowLeftRight, subtitle: 'Record rent and track spending by cost center.' },
    { text: 'Non-core profit and loss', link: '/non-core-business', icon: BookOpen, subtitle: 'Measure rental income and costs separately from sales.' },
    { text: 'Non-operating results', link: '/non-operating-results', icon: FileChartColumn, subtitle: 'Separate a one-off expense from recurring costs.' },
    { text: 'Accounts', link: '/accounts', icon: ListChecks, subtitle: 'Check balances, prepare statements and close a period.' }
];
