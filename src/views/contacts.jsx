/** Displays the customers and suppliers workspace. */
export default function Contacts() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Contacts</Heading>
            <Text color="secondary">Customers and suppliers</Text>
            <EmptyState title="Contacts is not configured yet" />
        </Stack>
    );
}
