/** Displays the financial statements workspace. */
export default function Reports() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Reports</Heading>
            <Text color="secondary">Financial statements</Text>
            <EmptyState title="Reports is not configured yet" />
        </Stack>
    );
}
