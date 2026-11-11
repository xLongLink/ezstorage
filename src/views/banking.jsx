/** Lists external transactions and internal transfers in one cash activity table. */
export default function Banking() {
    const today = new Date().toISOString().slice(0, 10);
    const [cashbook] = useApi('/api/transactions');
    const [accounts] = useApi('/api/accounts');
    const [transfers] = useApi('/api/transfers');
    const [categories] = useApi('/api/categories');
    const [transactionRequest, setTransactionRequest] = useState(null);
    const [transferRequest, setTransferRequest] = useState(null);
    const [voidTransaction, setVoidTransaction] = useState(null);
    const [voidTransfer, setVoidTransfer] = useState(null);
    const [categoryTransaction, setCategoryTransaction] = useState(null);
    const accountOptions = accounts.map((account) => ({ value: String(account.id), label: account.name }));
    const accountNames = new Map(accounts.map((account) => [account.id, account.name]));
    const categoryNames = new Map(categories.map((category) => [category.id, category.name]));
    const categoryOptions = [{ value: '', label: 'Uncategorized' }, ...categories.map((category) => ({ value: String(category.id), label: category.name }))];
    const entries = [
        ...cashbook.entries.map((record) => ({ id: `transaction-${record.id}`, kind: 'transaction', record })),
        ...transfers.map((record) => ({ id: `transfer-${record.id}`, kind: 'transfer', record })),
    ].sort((left, right) => (
        right.record.date.localeCompare(left.record.date)
        || right.record.id - left.record.id
        || left.kind.localeCompare(right.kind)
    ));

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Money in / out</Heading>
                <Stack direction="horizontal" gap={2}>
                    <Button label="Reconcile" href="/reconciliation" />
                    <Button label="Transfer money" disabled={accounts.length < 2} onClick={() => setTransferRequest(crypto.randomUUID())} />
                    <Button label="Add transaction" icon="plus" variant="primary" disabled={accounts.length === 0} onClick={() => setTransactionRequest(crypto.randomUUID())} />
                </Stack>
            </Stack>
            <Table
                data={entries}
                columns={[
                    { key: 'date', header: 'Date', renderCell: ({ record }) => record.date },
                    { key: 'kind', header: 'Type', renderCell: ({ kind, record }) => kind === 'transfer' ? 'Transfer' : record.direction === 'in' ? 'Money in' : 'Money out' },
                    {
                        key: 'account',
                        header: 'Account',
                        renderCell: ({ kind, record }) => kind === 'transfer'
                            ? `${accountNames.get(record.source_id)} → ${accountNames.get(record.destination_id)}`
                            : accountNames.get(record.account_id),
                    },
                    { key: 'description', header: 'Description', renderCell: ({ record }) => record.description },
                    {
                        key: 'category', header: 'Category', renderCell: ({ kind, record }) => kind === 'transfer' ? '—' : (
                            <Stack direction="horizontal" align="center" gap={2}>
                                <Text>{categoryNames.get(record.category_id) || 'Uncategorized'}</Text>
                                {!record.voided_at && <Button label="Categorize" onClick={() => setCategoryTransaction(record)} />}
                            </Stack>
                        ),
                    },
                    { key: 'amount_cents', header: 'Amount', renderCell: ({ record }) => (record.amount_cents / 100).toFixed(2) },
                    { key: 'status', header: 'Status', renderCell: ({ record }) => record.voided_at ? 'Voided' : 'Recorded' },
                    { key: 'void_reason', header: 'Void reason', renderCell: ({ record }) => record.void_reason || '—' },
                    {
                        key: 'void',
                        header: 'Correction',
                        renderCell: ({ kind, record }) => record.voided_at ? null : (
                            <Button
                                label={kind === 'transfer' ? 'Void transfer' : 'Void'}
                                variant="destructive"
                                onClick={() => kind === 'transfer' ? setVoidTransfer(record) : setVoidTransaction(record)}
                            />
                        ),
                    },
                ]}
            />
            <Dialog title="Add transaction" isOpen={transactionRequest !== null} onOpenChange={(open) => { if (!open) setTransactionRequest(null); }}>
                {transactionRequest !== null && (
                    <Form action={`/api/transactions?request_id=${transactionRequest}`} onSuccess={() => setTransactionRequest(null)}>
                        <DateInput name="date" label="Date" max={today} required />
                        <Selector name="account_id" label="Account" options={accountOptions} defaultValue={accounts.length === 1 ? String(accounts[0].id) : undefined} required />
                        <TextInput name="description" label="Description" maxLength={255} required />
                        <Selector name="category_id" label="Category" options={categoryOptions} defaultValue="" />
                        <Selector
                            name="direction"
                            label="Direction"
                            options={[{ value: 'in', label: 'Money in' }, { value: 'out', label: 'Money out' }]}
                            required
                        />
                        <NumberInput name="amount" label="Amount" min={0.01} max={999999999.99} step={0.01} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setTransactionRequest(null)} />
                            <Button label="Save transaction" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Void transaction" isOpen={voidTransaction !== null} onOpenChange={(open) => { if (!open) setVoidTransaction(null); }}>
                {voidTransaction !== null && (
                    <Form action={`/api/transactions/${voidTransaction.id}/void`} onSuccess={() => setVoidTransaction(null)}>
                        <MetadataList>
                            <MetadataListItem label="Date">{voidTransaction.date}</MetadataListItem>
                            <MetadataListItem label="Description">{voidTransaction.description}</MetadataListItem>
                            <MetadataListItem label="Amount">{(voidTransaction.amount_cents / 100).toFixed(2)}</MetadataListItem>
                        </MetadataList>
                        <TextInput name="reason" label="Reason" maxLength={500} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setVoidTransaction(null)} />
                            <Button label="Void transaction" type="submit" variant="destructive" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Transfer money" isOpen={transferRequest !== null} onOpenChange={(open) => { if (!open) setTransferRequest(null); }}>
                {transferRequest !== null && (
                    <Form action={`/api/transfers?request_id=${transferRequest}`} onSuccess={() => setTransferRequest(null)}>
                        <DateInput name="date" label="Date" max={today} required />
                        <Selector name="source_id" label="From account" options={accountOptions} required />
                        <Selector name="destination_id" label="To account" options={accountOptions} required />
                        <TextInput name="description" label="Description" defaultValue="Internal transfer" maxLength={255} required />
                        <NumberInput name="amount" label="Amount" min={0.01} max={999999999.99} step={0.01} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setTransferRequest(null)} />
                            <Button label="Transfer money" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Void transfer" isOpen={voidTransfer !== null} onOpenChange={(open) => { if (!open) setVoidTransfer(null); }}>
                {voidTransfer !== null && (
                    <Form action={`/api/transfers/${voidTransfer.id}/void`} onSuccess={() => setVoidTransfer(null)}>
                        <MetadataList>
                            <MetadataListItem label="Date">{voidTransfer.date}</MetadataListItem>
                            <MetadataListItem label="From account">{accountNames.get(voidTransfer.source_id)}</MetadataListItem>
                            <MetadataListItem label="To account">{accountNames.get(voidTransfer.destination_id)}</MetadataListItem>
                            <MetadataListItem label="Amount">{(voidTransfer.amount_cents / 100).toFixed(2)}</MetadataListItem>
                        </MetadataList>
                        <TextInput name="reason" label="Reason" maxLength={500} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setVoidTransfer(null)} />
                            <Button label="Void transfer" type="submit" variant="destructive" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Categorize transaction" isOpen={categoryTransaction !== null} onOpenChange={(open) => { if (!open) setCategoryTransaction(null); }}>
                {categoryTransaction !== null && (
                    <Form action={`/api/transactions/${categoryTransaction.id}/category`} onSuccess={() => setCategoryTransaction(null)}>
                        <MetadataList>
                            <MetadataListItem label="Date">{categoryTransaction.date}</MetadataListItem>
                            <MetadataListItem label="Description">{categoryTransaction.description}</MetadataListItem>
                        </MetadataList>
                        <Selector name="category_id" label="Category" options={categoryOptions} defaultValue={categoryTransaction.category_id === null ? '' : String(categoryTransaction.category_id)} />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setCategoryTransaction(null)} />
                            <Button label="Save category" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
        </Stack>
    );
}
