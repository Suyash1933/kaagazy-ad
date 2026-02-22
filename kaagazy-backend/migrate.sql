-- =============================================================================
-- Migration: move onboarding_status from users -> clinics
--            add document URL columns to clinics
-- Run once against kaagazy_dev database:
--   psql -U kaagazy -d kaagazy_dev -f migrate.sql
-- =============================================================================

-- 1. Remove onboarding_status from users
ALTER TABLE users DROP COLUMN IF EXISTS onboarding_status;

-- 2. Add onboarding_status to clinics
--    Reuses the existing PostgreSQL enum type onboarding_status_enum.
--    Default is 'documents_pending' because a clinic row is only created after
--    the clinic-details step is complete.
ALTER TABLE clinics
    ADD COLUMN IF NOT EXISTS onboarding_status onboarding_status_enum
        NOT NULL DEFAULT 'documents_pending';

-- 3. Add document S3 URL columns to clinics
ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_aadhar_url               VARCHAR(500);
ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_medical_registration_url  VARCHAR(500);
ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_medical_degree_url        VARCHAR(500);
ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_experience_url            VARCHAR(500);
