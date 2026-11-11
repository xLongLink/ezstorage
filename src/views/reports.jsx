/** Formats the server's integer-cent totals. */
function formatCents(cents) {
    return (cents / 100).toFixed(2);
}

/** Displays one categorized cash summary with scoped filters and movement details. */
export default function Reports() {
    const [accounts] = useApi('/api/accounts');
    const [draft, setDraft] = useState({ from_date: '', to_date: '', account_id: '' });
    const [applied, setApplied] = useState({ from_date: '', to_date: '', account_id: '' });
    const [filterOpen, setFilterOpen] = useState(false);
    const [detail, setDetail] = useState(null);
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
        ? `${applied.from_date} – ${applied.to_date}`
        : applied.from_date
            ? `From ${applied.from_date}`
            : applied.to_date
                ? `Through ${applied.to_date}`
                : 'All time';
    const rows = report.categories.map((category) => ({ ...category, id: `category-${category.category_id}`, total: false }));
    if (rows.length > 0) {
        rows.push({
            id: 'total', category: 'Total', total: true,
            total_in_cents: report.total_in_cents,
            total_out_cents: report.total_out_cents,
            net_cents: report.net_cents,
        });
    }
    const entries = detail === null ? [] : report.entries.filter((entry) => detail.total || entry.category_id === detail.category_id);

    /** Opens a filter draft without changing the displayed report. */
    function openFilters() {
        setDraft({ ...applied });
        setFilterOpen(true);
    }

    /** Applies a valid filter draft and closes stale movement details. */
    function applyFilters() {
        if (invalidRange) return;
        setApplied({ ...draft });
        setDetail(null);
        setFilterOpen(false);
    }

    /** Restores the unfiltered report. */
    function clearFilters() {
        const empty = { from_date: '', to_date: '', account_id: '' };
        setDraft(empty);
        setApplied(empty);
        setDetail(null);
        setFilterOpen(false);
    }

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Cash summary</Heading>
                <Stack direction="horizontal" align="center" gap={2}>
                    <Button label={`Filters · ${accountName} · ${period}`} icon="funnel" onClick={openFilters} />
                    <Link to={`/api/reports/cash.csv${suffix}`} download="cash-summary.csv">Export CSV</Link>
                </Stack>
            </Stack>
            <Table
                data={rows}
                columns={[
                    { key: 'category', header: 'Category', renderCell: (row) => row.total ? <Text weight="semibold">Total</Text> : row.category },
                    { key: 'total_in_cents', header: 'Money in', align: 'end', renderCell: (row) => formatCents(row.total_in_cents) },
                    { key: 'total_out_cents', header: 'Money out', align: 'end', renderCell: (row) => formatCents(row.total_out_cents) },
                    { key: 'net_cents', header: 'Net cash movement', align: 'end', renderCell: (row) => formatCents(row.net_cents) },
                    { key: 'details', header: 'Details', renderCell: (row) => <Button label="Movements" onClick={() => setDetail(row)} /> },
                ]}
            />
            <Dialog title="Filter cash summary" isOpen={filterOpen} onOpenChange={setFilterOpen}>
                {filterOpen && (
                    <Stack gap={3}>
                        <DateInput label="From date" value={draft.from_date || undefined} max={draft.to_date || undefined} onChange={(value) => setDraft({ ...draft, from_date: value || '' })} />
                        <DateInput label="To date" value={draft.to_date || undefined} min={draft.from_date || undefined} onChange={(value) => setDraft({ ...draft, to_date: value || '' })} />
                        <Selector label="Account" options={accountOptions} value={draft.account_id} onChange={(value) => setDraft({ ...draft, account_id: value || '' })} />
                        {invalidRange && <Text>From date must be on or before To date.</Text>}
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Clear filters" onClick={clearFilters} />
                            <Button label="Cancel" onClick={() => setFilterOpen(false)} />
                            <Button label="Apply filters" variant="primary" disabled={invalidRange} onClick={applyFilters} />
                        </Stack>
                    </Stack>
                )}
            </Dialog>
            <Dialog title={detail?.total ? 'Cash movements' : `Cash movements · ${detail?.category || ''}`} isOpen={detail !== null} onOpenChange={(open) => { if (!open) setDetail(null); }}>
                {detail !== null && (
                    <Stack gap={3}>
                        <Table
                            data={entries}
                            columns={[
                                { key: 'date', header: 'Date' },
                                { key: 'account', header: 'Account' },
                                { key: 'category', header: 'Category' },
                                { key: 'description', header: 'Description' },
                                { key: 'direction', header: 'Direction', renderCell: (entry) => entry.direction === 'in' ? 'Money in' : 'Money out' },
                                { key: 'amount_cents', header: 'Amount', align: 'end', renderCell: (entry) => formatCents(entry.amount_cents) },
                            ]}
                        />
                        <Stack direction="horizontal" justify="end">
                            <Button label="Close" onClick={() => setDetail(null)} />
                        </Stack>
                    </Stack>
                )}
            </Dialog>
        </Stack>
    );
}
