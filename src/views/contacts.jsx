/** Manages the shared customer and supplier address book. */
export default function Contacts() {
    const [contacts] = useApi('/api/contacts');
    const [search, setSearch] = useState('');
    const [editor, setEditor] = useState(null);
    const [statusContact, setStatusContact] = useState(null);
    const query = search.trim().toLocaleLowerCase();
    const roleLabels = { customer: 'Customer', supplier: 'Supplier', both: 'Customer & supplier' };
    const filteredContacts = contacts.filter((contact) => (
        [contact.name, contact.email, contact.tax_id, contact.billing_address].some((value) => value?.toLocaleLowerCase().includes(query))
    ));

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Contacts</Heading>
                <Button label="Add contact" icon="plus" variant="primary" onClick={() => setEditor({ contact: null })} />
            </Stack>
            <TextInput label="Search contacts" placeholder="Name, email, tax ID or address" value={search} onChange={setSearch} />
            {filteredContacts.length === 0 ? (
                <EmptyState title={contacts.length === 0 ? 'No contacts yet' : 'No matching contacts'} />
            ) : (
                <Table
                    data={filteredContacts}
                    columns={[
                        { key: 'name', header: 'Name' },
                        { key: 'role', header: 'Type', renderCell: (contact) => roleLabels[contact.role] },
                        { key: 'email', header: 'Email', renderCell: (contact) => contact.email || '—' },
                        { key: 'tax_id', header: 'Tax ID', renderCell: (contact) => contact.tax_id || '—' },
                        { key: 'billing_address', header: 'Billing address', renderCell: (contact) => contact.billing_address || '—' },
                        {
                            key: 'actions',
                            header: 'Actions',
                            renderCell: (contact) => (
                                <MoreMenu
                                    label={`Actions for ${contact.name}`}
                                    items={[
                                        { id: 'edit', label: 'Edit', onClick: () => setEditor({ contact }) },
                                        { id: 'archive', label: contact.archived_at ? 'Restore' : 'Archive', onClick: () => setStatusContact(contact) },
                                    ]}
                                />
                            ),
                        },
                    ]}
                />
            )}
            <Dialog title={editor?.contact ? 'Edit contact' : 'Add contact'} isOpen={editor !== null} onOpenChange={(open) => { if (!open) setEditor(null); }}>
                {editor !== null && (
                    <Form action={editor.contact ? `/api/contacts/${editor.contact.id}` : '/api/contacts'} method={editor.contact ? 'put' : 'post'} onSuccess={() => setEditor(null)}>
                        <TextInput name="name" label="Name" defaultValue={editor.contact?.name ?? ''} maxLength={255} required />
                        <Selector
                            name="role"
                            label="Type"
                            defaultValue={editor.contact?.role ?? 'customer'}
                            options={Object.entries(roleLabels).map(([value, label]) => ({ value, label }))}
                            required
                        />
                        <TextInput name="email" label="Email" type="email" defaultValue={editor.contact?.email ?? ''} maxLength={254} />
                        <TextInput name="tax_id" label="Tax ID" defaultValue={editor.contact?.tax_id ?? ''} maxLength={100} />
                        <TextArea name="billing_address" label="Billing address" defaultValue={editor.contact?.billing_address ?? ''} maxLength={2000} />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setEditor(null)} />
                            <Button label="Save contact" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title={statusContact?.archived_at ? 'Restore contact' : 'Archive contact'} isOpen={statusContact !== null} onOpenChange={(open) => { if (!open) setStatusContact(null); }}>
                {statusContact !== null && (
                    <Form action={`/api/contacts/${statusContact.id}/${statusContact.archived_at ? 'restore' : 'archive'}`} onSuccess={() => setStatusContact(null)}>
                        <Text>{statusContact.name}</Text>
                        {!statusContact.archived_at && <Text>The contact will be kept and can be restored later.</Text>}
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setStatusContact(null)} />
                            <Button label={statusContact.archived_at ? 'Restore contact' : 'Archive contact'} type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
        </Stack>
    );
}
