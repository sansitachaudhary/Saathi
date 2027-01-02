--- Run after 003_mentors.sql.
-- Transaction management is handled by the migration runner.

GRANT SELECT ON TABLE
    public.founders,
    public.businesses,
    public.transactions,
    public.weekly_reports,
    public.mentor_handoffs,
    public.mentors
TO authenticated;