/** Formats integer cents without losing the account-side sign. */
function money(cents) {
    return (cents / 100).toFixed(2);
}

/** Returns the original signed cash movement for a transaction. */
function transactionAmount(entry) {
    return entry.direction === 'in' ? entry.amount_cents : -entry.amount_cents;
}

/** Returns the original transfer amount on the reconciled account's side. */
function transferAmount(entry, accountId) {
    return entry.source_id === accountId ? -entry.amount_cents : entry.amount_cents;
}

/** Reconciles selected cash movements against a bank statement without changing money. */
export default function Reconciliation() {
    const today = new Date().toISOString().slice(0, 10);
    const [reconciliations] = useApi('/api/reconciliations');
    const [accounts] = useApi('/api/accounts');
    const [cashbook] = useApi('/api/transactions');
    const [transfers] = useApi('/api/transfers');
    const [editor, setEditor] = useState(null);
    const [detailId, setDetailId] = useState(null);
    const [undoId, setUndoId] = useState(null);
    const accountNames = new Map(accounts.map((account) => [account.id, account.name]));
    const history = [...reconciliations].sort((left, right) => right.date.localeCompare(left.date) || right.id - left.id);
    const latestByAccount = new Map();
    for (const record of history) {
        if (!record.voided_at && !latestByAccount.has(record.account_id)) {
            latestByAccount.set(record.account_id, record);
        }
    }
    const account = accounts.find((record) => String(record.id) === editor?.account);
    const latest = account ? latestByAccount.get(account.id) : null;
    const opening = latest?.closing_cents ?? account?.opening_cents ?? 0;
    const minimumDate = latest
        ? new Date(Date.parse(`${latest.date}T00:00:00Z`) + 86400000).toISOString().slice(0, 10)
        : undefined;
    const dateValid = Boolean(editor?.date && editor.date <= today && (!latest || editor.date > latest.date));
    const active = reconciliations.filter((record) => !record.voided_at && record.account_id === account?.id);
    const clearedTransactions = new Set(active.flatMap((record) => record.transaction_ids));
    const clearedTransfers = new Set(active.flatMap((record) => record.transfer_ids));
    const eligibleTransactions = cashbook.entries.filter((entry) => (
        account && dateValid && entry.account_id === account.id && !entry.voided_at
        && entry.date <= editor.date && !clearedTransactions.has(entry.id)
    ));
    const eligibleTransfers = transfers.filter((entry) => (
        account && dateValid && (entry.source_id === account.id || entry.destination_id === account.id)
        && !entry.voided_at && entry.date <= editor.date && !clearedTransfers.has(entry.id)
    ));
    const selectedTransactions = eligibleTransactions.filter((entry) => editor.transactionIds.includes(String(entry.id)));
    const selectedTransfers = eligibleTransfers.filter((entry) => editor.transferIds.includes(String(entry.id)));
    const staleSelection = Boolean(editor && (
        selectedTransactions.length !== editor.transactionIds.length || selectedTransfers.length !== editor.transferIds.length
    ));
    const cleared = selectedTransactions.reduce((total, entry) => total + transactionAmount(entry), 0)
        + selectedTransfers.reduce((total, entry) => total + transferAmount(entry, account.id), 0);
    const closing = editor?.closing === null || !editor ? null : Math.round(editor.closing * 100);
    const difference = closing === null ? null : closing - opening - cleared;
    const canSubmit = Boolean(account && dateValid && Number.isSafeInteger(closing) && difference === 0 && !staleSelection);
    const detail = reconciliations.find((record) => record.id === detailId);
    const undo = reconciliations.find((record) => record.id === undoId);
    const detailEntries = detail ? [
        ...cashbook.entries.filter((entry) => detail.transaction_ids.includes(entry.id)).map((entry) => ({
            id: `transaction-${entry.id}`, date: entry.date, kind: 'Transaction', description: entry.description,
            amount: transactionAmount(entry),
        })),
        ...transfers.filter((entry) => detail.transfer_ids.includes(entry.id)).map((entry) => ({
            id: `transfer-${entry.id}`, date: entry.date, kind: 'Transfer',
            description: `${entry.description} · ${accountNames.get(entry.source_id)} → ${accountNames.get(entry.destination_id)}`,
            amount: transferAmount(entry, detail.account_id),
        })),
    ].sort((left, right) => left.date.localeCompare(right.date) || left.id.localeCompare(right.id)) : [];

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3} wrap="wrap">
                <Heading level={1}>Bank reconciliation</Heading>
                <Stack direction="horizontal" gap={2}>
                    <Button label="Banking" href="/banking" />
                    <Button
                        label="Reconcile statement"
                        variant="primary"
                        disabled={accounts.length === 0}
                        onClick={() => setEditor({
                            requestId: crypto.randomUUID(), account: accounts.length === 1 ? String(accounts[0].id) : null,
                            date: undefined, closing: null, transactionIds: [], transferIds: [],
                        })}
                    />
                </Stack>
            </Stack>
            {accounts.length === 0 && <Text>Add a bank account before reconciling a statement.</Text>}
            {history.length === 0 ? <Text>No statements reconciled yet.</Text> : (
                <Table
                    data={history}
                    columns={[
                        { key: 'account', header: 'Account', renderCell: (record) => accountNames.get(record.account_id) },
                        { key: 'date', header: 'Statement date' },
                        { key: 'opening', header: 'Opening', align: 'end', renderCell: (record) => money(record.opening_cents) },
                        { key: 'closing', header: 'Closing', align: 'end', renderCell: (record) => money(record.closing_cents) },
                        { key: 'status', header: 'Status', renderCell: (record) => record.voided_at ? 'Undone' : 'Reconciled' },
                        {
                            key: 'actions', header: 'Actions', renderCell: (record) => (
                                <Stack direction="horizontal" gap={2}>
                                    <Button label="View" onClick={() => setDetailId(record.id)} />
                                    {latestByAccount.get(record.account_id)?.id === record.id && (
                                        <Button label="Undo" variant="destructive" onClick={() => setUndoId(record.id)} />
                                    )}
                                </Stack>
                            ),
                        },
                    ]}
                />
            )}
            <Dialog title="Reconcile statement" isOpen={editor !== null} onOpenChange={(open) => { if (!open) setEditor(null); }}>
                {editor !== null && (
                    <Form action={`/api/reconciliations?request_id=${editor.requestId}`} onSuccess={() => setEditor(null)}>
                        <Selector
                            name="account_id"
                            label="Account"
                            options={accounts.map((record) => ({ value: String(record.id), label: record.name }))}
                            value={editor.account}
                            onChange={(account) => setEditor({ ...editor, account, transactionIds: [], transferIds: [] })}
                            required
                        />
                        <DateInput
                            name="date"
                            label="Statement date"
                            value={editor.date}
                            min={minimumDate}
                            max={today}
                            onChange={(date) => setEditor({ ...editor, date, transactionIds: [], transferIds: [] })}
                            required
                        />
                        {latest && <Text type="supporting">Previous statement: {latest.date}. Choose a later date.</Text>}
                        {editor.date && !dateValid && <Text>Choose a statement date after the previous statement and no later than today.</Text>}
                        <NumberInput
                            name="closing"
                            label="Statement closing balance"
                            value={editor.closing}
                            onChange={(closing) => setEditor({ ...editor, closing })}
                            min={-999999999.99}
                            max={999999999.99}
                            step={0.01}
                            required
                        />
                        <MultiSelector
                            name="transaction_ids"
                            label="Cleared transactions"
                            options={eligibleTransactions.map((entry) => ({
                                value: String(entry.id), label: `${entry.date} · ${entry.description} · ${money(transactionAmount(entry))}`,
                            }))}
                            value={editor.transactionIds}
                            onChange={(transactionIds) => setEditor({ ...editor, transactionIds })}
                            disabled={!account || !dateValid}
                            hasSearch
                        />
                        <MultiSelector
                            name="transfer_ids"
                            label="Cleared transfers"
                            options={eligibleTransfers.map((entry) => ({
                                value: String(entry.id),
                                label: `${entry.date} · ${entry.description} · ${accountNames.get(entry.source_id)} → ${accountNames.get(entry.destination_id)} · ${money(transferAmount(entry, account.id))}`,
                            }))}
                            value={editor.transferIds}
                            onChange={(transferIds) => setEditor({ ...editor, transferIds })}
                            disabled={!account || !dateValid}
                            hasSearch
                        />
                        {account && dateValid && eligibleTransactions.length === 0 && eligibleTransfers.length === 0 && (
                            <Text type="supporting">No uncleared movements through this date. You can reconcile an unchanged balance.</Text>
                        )}
                        <Stack gap={2}>
                            <Text>Opening balance: {account ? money(opening) : '—'}</Text>
                            <Text>Cleared total: {money(cleared)}</Text>
                            <Text>Statement closing: {closing === null ? '—' : money(closing)}</Text>
                            <Text weight="semibold">Difference: {difference === null ? '—' : money(difference)}</Text>
                        </Stack>
                        {staleSelection && <Text>Some selected movements are no longer eligible. Change the account or date to reset your selection.</Text>}
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setEditor(null)} />
                            <Button label="Complete reconciliation" type="submit" variant="primary" disabled={!canSubmit} />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Statement details" isOpen={detail !== undefined} onOpenChange={(open) => { if (!open) setDetailId(null); }}>
                {detail && (
                    <Stack gap={3}>
                        <Text>{accountNames.get(detail.account_id)} · {detail.date} · {detail.voided_at ? 'Undone' : 'Reconciled'}</Text>
                        <Text>Opening balance: {money(detail.opening_cents)}</Text>
                        <Text>Closing balance: {money(detail.closing_cents)}</Text>
                        {detail.voided_at && <Text>Undo reason: {detail.void_reason}</Text>}
                        {detailEntries.length === 0 ? <Text>No cleared movements.</Text> : (
                            <Table
                                data={detailEntries}
                                columns={[
                                    { key: 'date', header: 'Date' },
                                    { key: 'kind', header: 'Type' },
                                    { key: 'description', header: 'Description' },
                                    { key: 'amount', header: 'Signed amount', align: 'end', renderCell: (entry) => money(entry.amount) },
                                ]}
                            />
                        )}
                        <Stack direction="horizontal" justify="end">
                            <Button label="Close" onClick={() => setDetailId(null)} />
                        </Stack>
                    </Stack>
                )}
            </Dialog>
            <Dialog title="Undo reconciliation" isOpen={undo !== undefined} onOpenChange={(open) => { if (!open) setUndoId(null); }}>
                {undo && (
                    <Form action={`/api/reconciliations/${undo.id}/void`} onSuccess={() => setUndoId(null)}>
                        <Text>{accountNames.get(undo.account_id)} · {undo.date} · {money(undo.closing_cents)}</Text>
                        <Text>This releases the cleared movements without changing money. The statement and reason remain in history.</Text>
                        <TextInput name="reason" label="Reason" maxLength={500} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setUndoId(null)} />
                            <Button
                                label="Undo reconciliation"
                                type="submit"
                                variant="destructive"
                                disabled={latestByAccount.get(undo.account_id)?.id !== undo.id}
                            />
                        </Stack>
                    </Form>
                )}
            </Dialog>
        </Stack>
    );
}
