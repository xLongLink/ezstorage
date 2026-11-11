/** Formats server-calculated cents without aggregating cash amounts locally. */
function formatCents(cents) {
    return (cents / 100).toFixed(2);
}

/** Displays external cash movements for an explicitly applied period and account. */
export default function Reports() {
    const [accounts] = useApi('/api/accounts');
    const [draft, setDraft] = useState({ from_date: '', to_date: '', account_id: '' });
    const [applied, setApplied] = useState({ from_date: '', to_date: '', account_id: '' });
    const invalidRange = Boolean(draft.from_date && draft.to_date && draft.from_date > draft.to_date);
    const query = Object.entries(applied)
        .filter(([, value]) => value !== '')
        .map(([name, value]) => `${name}=${encodeURIComponent(value)}`)
        .join('&');
    const suffix = query ? `?${query}` : '';
    const [report] = useApi(`/api/reports/cash${suffix}`);
    const accountOptions = [
        { value: '', label: 'All accounts' },
        ...accounts.map((account) => ({ value: String(account.id), label: account.name })),
    ];
    const accountName = applied.account_id
        ? accounts.find((account) => String(account.id) === applied.account_id)?.name || 'Selected account'
        : 'All accounts';
    const period = applied.from_date && applied.to_date
        ? `${applied.from_date} to ${applied.to_date}`
        : applied.from_date
            ? `From ${applied.from_date}`
            : applied.to_date
                ? `Through ${applied.to_date}`
                : 'All time';

    /** Clears both the editable filters and the displayed report scope. */
    function clearFilters() {
        const empty = { from_date: '', to_date: '', account_id: '' };
        setDraft(empty);
        setApplied(empty);
    }

    /** Keeps invalid date ranges out of the report request and export. */
    function applyFilters() {
        if (!invalidRange) setApplied({ ...draft });
    }

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Reports</Heading>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={2}>Cash summary</Heading>
                <Link to={`/api/reports/cash.csv${suffix}`} download="cash-summary.csv">Export CSV</Link>
            </Stack>
            <Stack direction="horizontal" align="end" gap={3} wrap="wrap">
                <DateInput label="From date" value={draft.from_date || undefined} onChange={(value) => setDraft({ ...draft, from_date: value || '' })} />
                <DateInput label="To date" value={draft.to_date || undefined} onChange={(value) => setDraft({ ...draft, to_date: value || '' })} />
                <Selector label="Account" options={accountOptions} value={draft.account_id} onChange={(value) => setDraft({ ...draft, account_id: value || '' })} />
                <Button label="Apply filters" variant="primary" disabled={invalidRange} onClick={applyFilters} />
                <Button label="Clear filters" onClick={clearFilters} />
            </Stack>
            {invalidRange && <Text>From date must be on or before To date. The report below still uses the applied filters.</Text>}
            <Text>{period} · {accountName}</Text>
            <Text>External cash movements only; excludes opening balances, internal transfers, voided movements, and unpaid invoices and bills.</Text>
            <Stack direction="horizontal" gap={8} wrap="wrap">
                <Stack gap={1}>
                    <Text>Money in</Text>
                    <Text type="large" hasTabularNumbers>{formatCents(report.total_in_cents)}</Text>
                </Stack>
                <Stack gap={1}>
                    <Text>Money out</Text>
                    <Text type="large" hasTabularNumbers>{formatCents(report.total_out_cents)}</Text>
                </Stack>
                <Stack gap={1}>
                    <Text>Net cash movement</Text>
                    <Text type="large" hasTabularNumbers>{formatCents(report.net_cents)}</Text>
                </Stack>
            </Stack>
            {report.entries.length === 0 ? (
                <Text>No cash movements for the applied filters.</Text>
            ) : (
                <Stack gap={4}>
                    <Heading level={3}>By category</Heading>
                    <Table
                        data={report.categories}
                        columns={[
                            { key: 'category', header: 'Category' },
                            { key: 'total_in_cents', header: 'Money in', align: 'end', renderCell: (category) => formatCents(category.total_in_cents) },
                            { key: 'total_out_cents', header: 'Money out', align: 'end', renderCell: (category) => formatCents(category.total_out_cents) },
                            { key: 'net_cents', header: 'Net cash movement', align: 'end', renderCell: (category) => formatCents(category.net_cents) },
                        ]}
                    />
                    <Heading level={3}>Cash movements</Heading>
                    <Table
                        data={report.entries}
                        columns={[
                            { key: 'date', header: 'Date' },
                            { key: 'account', header: 'Account' },
                            { key: 'category', header: 'Category' },
                            { key: 'description', header: 'Description' },
                            { key: 'direction', header: 'Direction', renderCell: (entry) => entry.direction === 'in' ? 'Money in' : 'Money out' },
                            { key: 'amount_cents', header: 'Amount', align: 'end', renderCell: (entry) => formatCents(entry.amount_cents) },
                        ]}
                    />
                </Stack>
            )}
        </Stack>
    );
}
