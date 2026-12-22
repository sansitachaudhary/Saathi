
-- =========================================
-- SAATHI: INITIAL DATABASE SCHEMA
-- Migration: 001_initial_schema.sql
-- =========================================

-- 1. EXTENSIONS
CREATE EXTENSION IF NOT EXISTS pgcrypto;


-- 2. FOUNDERS
CREATE TABLE public.founders (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT,
    phone_number TEXT UNIQUE,
    location TEXT,
    preferred_language TEXT DEFAULT 'en',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);


-- 3. BUSINESSES
CREATE TABLE public.businesses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    founder_id UUID NOT NULL
        REFERENCES public.founders(id) ON DELETE RESTRICT,
    business_name VARCHAR(200) NOT NULL,
    business_type VARCHAR(100),
    starting_capital NUMERIC(14,2)
        CHECK (starting_capital >= 0),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);


-- 4. TRANSACTIONS
CREATE TABLE public.transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL
        REFERENCES public.businesses(id) ON DELETE RESTRICT,
    transaction_type VARCHAR(20) NOT NULL
        CHECK (transaction_type IN ('income', 'expense')),
    amount NUMERIC(14,2) NOT NULL CHECK (amount > 0),
    quantity NUMERIC(12,2),
    description TEXT,
    transaction_date DATE NOT NULL DEFAULT CURRENT_DATE,
    confirmation_status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (confirmation_status IN ('pending', 'confirmed', 'rejected')),
    source VARCHAR(30) DEFAULT 'manual',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);


-- 5. WEEKLY REPORTS
CREATE TABLE public.weekly_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL
        REFERENCES public.businesses(id) ON DELETE RESTRICT,
    week_start_date DATE NOT NULL,
    total_sales NUMERIC(14,2) NOT NULL DEFAULT 0,
    total_expenses NUMERIC(14,2) NOT NULL DEFAULT 0,
    net_profit NUMERIC(14,2) NOT NULL DEFAULT 0,
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (business_id, week_start_date)
);


-- 6. INDEXES
CREATE INDEX idx_businesses_founder
ON public.businesses(founder_id);

CREATE INDEX idx_transactions_business_date
ON public.transactions(business_id, transaction_date);

CREATE INDEX idx_transactions_status
ON public.transactions(confirmation_status);

CREATE INDEX idx_weekly_reports_business
ON public.weekly_reports(business_id);


-- 7. ENABLE ROW LEVEL SECURITY
ALTER TABLE public.founders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.businesses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.weekly_reports ENABLE ROW LEVEL SECURITY;


-- 8. FOUNDERS SECURITY POLICIES

CREATE POLICY "Founders can view their own profile"
ON public.founders
FOR SELECT TO authenticated
USING (id = auth.uid());

CREATE POLICY "Founders can create their own profile"
ON public.founders
FOR INSERT TO authenticated
WITH CHECK (id = auth.uid());

CREATE POLICY "Founders can update their own profile"
ON public.founders
FOR UPDATE TO authenticated
USING (id = auth.uid())
WITH CHECK (id = auth.uid());


-- 9. BUSINESSES SECURITY POLICIES

CREATE POLICY "Founders can manage their own businesses"
ON public.businesses
FOR ALL TO authenticated
USING (founder_id = auth.uid())
WITH CHECK (founder_id = auth.uid());


-- 10. TRANSACTIONS SECURITY POLICIES

CREATE POLICY "Founders can manage their own transactions"
ON public.transactions
FOR ALL TO authenticated
USING (
    EXISTS (
        SELECT 1
        FROM public.businesses
        WHERE businesses.id = transactions.business_id
        AND businesses.founder_id = auth.uid()
    )
)
WITH CHECK (
    EXISTS (
        SELECT 1
        FROM public.businesses
        WHERE businesses.id = transactions.business_id
        AND businesses.founder_id = auth.uid()
    )
);


-- 11. WEEKLY REPORTS SECURITY POLICIES

CREATE POLICY "Founders can view their own weekly reports"
ON public.weekly_reports
FOR SELECT TO authenticated
USING (
    EXISTS (
        SELECT 1
        FROM public.businesses
        WHERE businesses.id = weekly_reports.business_id
        AND businesses.founder_id = auth.uid()
    )
);
