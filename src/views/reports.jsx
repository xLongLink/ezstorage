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
        ...accounts.map((account) => ({ value: String(account.id), label: account.name }))
    ];
    const accountName = applied.account_id
        ? accounts.find((account) => String(account.id) === applied.account_id)?.name || 'Selected account'
        : 'All accounts';
    const period =
        applied.from_date && applied.to_date
            ? `${applied.from_date} – ${applied.to_date}`
            : applied.from_date
              ? `From ${applied.from_date}`
              : applied.to_date
                ? `Through ${applied.to_date}`
                : 'All time';
    const rows = report.categories.map((category) => ({
        ...category,
        id: `category-${category.category_id}`,
        total: false
    }));
    if (rows.length > 0) {
        rows.push({
            id: 'total',
            category: 'Total',
            total: true,
            total_in_cents: report.total_in_cents,
            total_out_cents: report.total_out_cents,
            net_cents: report.net_cents
        });
    }
    const entries =
        detail === null
            ? []
            : report.entries.filter((entry) => detail.total || entry.category_id === detail.category_id);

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
                    <Button onClick={openFilters} variant="outline">
                        <Icon icon="funnel" />
                        {`Filters · ${accountName} · ${period}`}
                    </Button>
                    <Link download="cash-summary.csv" href={`/api/reports/cash.csv${suffix}`}>
                        Export CSV
                    </Link>
                </Stack>
            </Stack>
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead scope="col">Category</TableHead>
                        <TableHead scope="col" align="end">
                            Money in
                        </TableHead>
                        <TableHead scope="col" align="end">
                            Money out
                        </TableHead>
                        <TableHead scope="col" align="end">
                            Net cash movement
                        </TableHead>
                        <TableHead scope="col">Details</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {rows.map((row) => (
                        <TableRow key={row.id}>
                            <TableCell>{row.total ? <Text weight="semibold">Total</Text> : row.category}</TableCell>
                            <TableCell align="end">{formatCents(row.total_in_cents)}</TableCell>
                            <TableCell align="end">{formatCents(row.total_out_cents)}</TableCell>
                            <TableCell align="end">{formatCents(row.net_cents)}</TableCell>
                            <TableCell>
                                <Button onClick={() => setDetail(row)} variant="outline">
                                    Movements
                                </Button>
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
            <Dialog title="Filter cash summary" onOpenChange={setFilterOpen} open={filterOpen}>
                {filterOpen && (
                    <Stack gap={3}>
                        <Input
                            label="From date"
                            max={draft.to_date || undefined}
                            type="date"
                            onChange={(event) => setDraft({ ...draft, from_date: event.currentTarget.value || '' })}
                            value={draft.from_date}
                        />
                        <Input
                            label="To date"
                            min={draft.from_date || undefined}
                            type="date"
                            onChange={(event) => setDraft({ ...draft, to_date: event.currentTarget.value || '' })}
                            value={draft.to_date}
                        />
                        <Select
                            label="Account"
                            options={accountOptions}
                            value={draft.account_id}
                            onValueChange={(value) => setDraft({ ...draft, account_id: value || '' })}
                        />
                        {invalidRange && <Text>From date must be on or before To date.</Text>}
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button onClick={clearFilters} variant="outline">
                                Clear filters
                            </Button>
                            <Button onClick={() => setFilterOpen(false)} variant="outline">
                                Cancel
                            </Button>
                            <Button variant="primary" disabled={invalidRange} onClick={applyFilters}>
                                Apply filters
                            </Button>
                        </Stack>
                    </Stack>
                )}
            </Dialog>
            <Dialog
                title={detail?.total ? 'Cash movements' : `Cash movements · ${detail?.category || ''}`}
                onOpenChange={(open) => {
                    if (!open) setDetail(null);
                }}
                open={detail !== null}
            >
                {detail !== null && (
                    <Stack gap={3}>
                        <Table>
                            <TableHeader>
                                <TableRow>
                                    <TableHead scope="col">Date</TableHead>
                                    <TableHead scope="col">Account</TableHead>
                                    <TableHead scope="col">Category</TableHead>
                                    <TableHead scope="col">Description</TableHead>
                                    <TableHead scope="col">Direction</TableHead>
                                    <TableHead scope="col" align="end">
                                        Amount
                                    </TableHead>
                                </TableRow>
                            </TableHeader>
                            <TableBody>
                                {entries.map((row) => (
                                    <TableRow key={row.id}>
                                        <TableCell>{row.date}</TableCell>
                                        <TableCell>{row.account}</TableCell>
                                        <TableCell>{row.category}</TableCell>
                                        <TableCell>{row.description}</TableCell>
                                        <TableCell>{row.direction === 'in' ? 'Money in' : 'Money out'}</TableCell>
                                        <TableCell align="end">{formatCents(row.amount_cents)}</TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                        <Stack direction="horizontal" justify="end">
                            <Button onClick={() => setDetail(null)} variant="outline">
                                Close
                            </Button>
                        </Stack>
                    </Stack>
                )}
            </Dialog>
        </Stack>
    );
}
