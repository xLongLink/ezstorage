/** Displays the invoices and customers workspace. */
export default function Sales() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Sales</Heading>
            <Text color="secondary">Invoices and customers</Text>
            <EmptyState title="Sales is not configured yet" />
        </Stack>
    );
}
