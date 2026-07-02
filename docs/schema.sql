-- ============================================================================
-- Personal AI Stylist — v1 (Local-First MVP)
-- Database Schema (MySQL 8.x)
-- Derived from: PRD_AI_Stylist_v1.md, SRS_AI_Stylist_v1.md, Architecture.md
-- Document version: 1.0   |   Date: 2026-06-28
-- ============================================================================
-- Conventions:
--   * InnoDB everywhere (FK + transaction support).
--   * utf8mb4 everywhere (emoji-safe, future-proof for tags/notes).
--   * Every user-owned table carries user_id (NFR-8 — multi-user-ready).
--   * Audit-trail tables (preference_weights, feedback) are APPEND-ONLY:
--     no UPDATE/DELETE statements are expected in app code — only INSERT.
--   * Sensitive profile fields are stored as *_enc (VARBINARY) — encrypted
--     at the application layer (AES-GCM/Fernet) before INSERT, per the
--     resolved decision in Architecture.md §5. MySQL never sees plaintext.
-- ============================================================================
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
-- ----------------------------------------------------------------------------
-- 1. USERS
-- ----------------------------------------------------------------------------
CREATE TABLE users (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    -- bcrypt, cost >= 10 (SRS-FR-1.2)
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
    CONSTRAINT uq_users_email UNIQUE (email)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 2. PASSWORD_RESET_TOKENS  (supports SRS-FR-1.3 — not user-visible data)
-- ----------------------------------------------------------------------------
CREATE TABLE password_reset_tokens (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    token_hash VARCHAR(255) NOT NULL,
    -- store hash of token, never raw token
    expires_at DATETIME(3) NOT NULL,
    -- created_at + 30 min (SRS-FR-1.3)
    used_at DATETIME(3) NULL,
    -- NULL = unused; set once consumed
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT uq_reset_token_hash UNIQUE (token_hash),
    CONSTRAINT fk_reset_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_reset_user (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 3. USER_PROFILE  (1:1 with users — styling/body profile, SRS-FR-3.x)
--    Sensitive appearance/body fields are encrypted at rest (*_enc columns,
--    Architecture.md §5). Non-sensitive structural fields stay plaintext
--    queryable (e.g. preferred_fits as JSON) since they aren't personally
--    identifying in the same way body measurements/appearance are.
-- ----------------------------------------------------------------------------
CREATE TABLE user_profile (
    user_id BIGINT UNSIGNED PRIMARY KEY,
    -- Core onboarding fields (SRS-FR-3.1) — encrypted (appearance/body data)
    height_cm_enc VARBINARY(255) NULL,
    weight_kg_enc VARBINARY(255) NULL,
    body_shape_enc VARBINARY(255) NULL,
    skin_tone_enc VARBINARY(255) NULL,
    -- Non-sensitive structural preferences — plaintext, queryable
    preferred_fits JSON NULL,
    -- e.g. ["Slim","Regular"]
    colors_to_avoid JSON NULL,
    -- e.g. ["Neon Green"]
    -- Extended/optional fields (SRS-FR-3.2) — encrypted (appearance/identity)
    shoulder_cm_enc VARBINARY(255) NULL,
    waist_cm_enc VARBINARY(255) NULL,
    chest_cm_enc VARBINARY(255) NULL,
    hair_color_enc VARBINARY(255) NULL,
    eye_color_enc VARBINARY(255) NULL,
    face_shape_enc VARBINARY(255) NULL,
    age_enc VARBINARY(255) NULL,
    gender_enc VARBINARY(255) NULL,
    -- Extended/optional fields — non-sensitive, plaintext
    style_preferences JSON NULL,
    budget_preference VARCHAR(50) NULL,
    favorite_brands JSON NULL,
    lifestyle VARCHAR(100) NULL,
    profession VARCHAR(100) NULL,
    weather_preference VARCHAR(50) NULL,
    confidence_level TINYINT NULL,
    -- e.g. 1-5 scale
    fashion_goals JSON NULL,
    profile_completed_at DATETIME(3) NULL,
    -- drives onboarding-gate logic
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 4. USER_SETTINGS  (1:1 with users — app-behavior config, not appearance)
--    Split from user_profile because settings (a) are not encrypted,
--    (b) change for different reasons/frequency than profile data, and
--    (c) keep the encrypted profile table free of unrelated config churn.
-- ----------------------------------------------------------------------------
CREATE TABLE user_settings (
    user_id BIGINT UNSIGNED PRIMARY KEY,
    repeat_avoidance_days SMALLINT UNSIGNED NOT NULL DEFAULT 5,
    -- Architecture.md §6
    weight_learning_threshold SMALLINT UNSIGNED NOT NULL DEFAULT 3,
    -- negative signals to trigger shift
    weight_learning_window_days SMALLINT UNSIGNED NOT NULL DEFAULT 30,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_settings_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 5. CATEGORIES  (data-driven, not a hardcoded enum — SRS-FR-2.4)
--    New categories addable via INSERT, no code deploy or migration needed.
-- ----------------------------------------------------------------------------
CREATE TABLE categories (
    id SMALLINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    parent_id SMALLINT UNSIGNED NULL,
    -- optional grouping, e.g. "Sneakers" under "Shoes"
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_category_name UNIQUE (name),
    CONSTRAINT fk_category_parent FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE
    SET NULL
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
INSERT INTO categories (name)
VALUES ('Shirts'),
    ('T-Shirts'),
    ('Pants'),
    ('Jeans'),
    ('Trousers'),
    ('Shorts'),
    ('Jackets'),
    ('Hoodies'),
    ('Suits'),
    ('Shoes'),
    ('Sneakers'),
    ('Boots'),
    ('Watches'),
    ('Bracelets'),
    ('Rings'),
    ('Chains'),
    ('Belts'),
    ('Sunglasses'),
    ('Bags'),
    ('Hats');
-- ----------------------------------------------------------------------------
-- 6. COLOR_SYNONYMS  (Architecture.md §6 — resolved: lookup-table matching,
--    not fuzzy string distance, for natural-language color search)
-- ----------------------------------------------------------------------------
CREATE TABLE color_synonyms (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    canonical_color VARCHAR(50) NOT NULL,
    -- e.g. "Black"
    synonym VARCHAR(50) NOT NULL,
    -- e.g. "Charcoal", "Jet Black"
    CONSTRAINT uq_color_synonym UNIQUE (canonical_color, synonym),
    INDEX idx_synonym (synonym)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 7. WARDROBE_ITEMS  (SRS-FR-2.x)
--    Minimal required: category, color, image_path, season/occasion (FR-2.1).
--    Optional fields all nullable so entry stays fast (FR-2.3).
-- ----------------------------------------------------------------------------
CREATE TABLE wardrobe_items (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    category_id SMALLINT UNSIGNED NOT NULL,
    -- Minimal required fields (FR-2.1)
    color VARCHAR(50) NOT NULL,
    image_path VARCHAR(500) NOT NULL,
    -- filesystem-relative path only (FR-2.6)
    season ENUM('Spring', 'Summer', 'Autumn', 'Winter', 'All-Season') NOT NULL,
    occasion VARCHAR(100) NOT NULL,
    -- e.g. "Business Casual", "Formal", "Casual"
    -- Optional/extended fields (FR-2.2)
    fabric VARCHAR(50) NULL,
    texture VARCHAR(50) NULL,
    fit VARCHAR(50) NULL,
    brand VARCHAR(100) NULL,
    style VARCHAR(100) NULL,
    pattern VARCHAR(50) NULL,
    condition_status ENUM(
        'Clean',
        'In Laundry',
        'Needs Repair',
        'Donated/Removed'
    ) NOT NULL DEFAULT 'Clean',
    -- drives FR-4.5 exclusion rule
    purchase_date DATE NULL,
    favorite_level TINYINT NULL,
    -- e.g. 1-5
    material VARCHAR(50) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    -- soft delete (preserve outfit_items history)
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_item_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_item_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT,
    INDEX idx_item_user (user_id),
    INDEX idx_item_user_category (user_id, category_id),
    INDEX idx_item_user_color (user_id, color),
    INDEX idx_item_condition (user_id, condition_status)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 8. WARDROBE_ITEM_TAGS  (tags are unbounded/many-per-item → own table,
--    not a JSON blob, so they stay indexable for natural-language search)
-- ----------------------------------------------------------------------------
CREATE TABLE wardrobe_item_tags (
    item_id BIGINT UNSIGNED NOT NULL,
    tag VARCHAR(50) NOT NULL,
    PRIMARY KEY (item_id, tag),
    CONSTRAINT fk_tag_item FOREIGN KEY (item_id) REFERENCES wardrobe_items(id) ON DELETE CASCADE,
    INDEX idx_tag (tag)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 9. OUTFITS  (SRS-FR-8.x — suggested vs. worn)
-- ----------------------------------------------------------------------------
CREATE TABLE outfits (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    status ENUM('suggested', 'worn') NOT NULL DEFAULT 'suggested',
    score DECIMAL(6, 2) NULL,
    -- total CKPL score at suggestion time
    weather_snapshot JSON NULL,
    -- {"temp_c":24,"condition":"Clear","source":"open-meteo"}
    reasoning_snapshot JSON NULL,
    -- Layer 2/3 weighted-factor reasoning (FR-4.4)
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    -- suggested_at
    confirmed_worn_at DATETIME(3) NULL,
    -- set only on "Confirm I wore this"
    CONSTRAINT fk_outfit_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_outfit_user_status (user_id, status),
    INDEX idx_outfit_user_created (user_id, created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 10. OUTFIT_ITEMS  (many-to-many join: outfits <-> wardrobe_items)
-- ----------------------------------------------------------------------------
CREATE TABLE outfit_items (
    outfit_id BIGINT UNSIGNED NOT NULL,
    item_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (outfit_id, item_id),
    CONSTRAINT fk_oi_outfit FOREIGN KEY (outfit_id) REFERENCES outfits(id) ON DELETE CASCADE,
    CONSTRAINT fk_oi_item FOREIGN KEY (item_id) REFERENCES wardrobe_items(id) ON DELETE RESTRICT,
    -- preserve outfit history integrity
    INDEX idx_oi_item (item_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 11. FEEDBACK  (SRS-FR-7.1/7.2 — APPEND-ONLY audit trail)
-- ----------------------------------------------------------------------------
CREATE TABLE feedback (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    outfit_id BIGINT UNSIGNED NOT NULL,
    type ENUM('explicit', 'implicit') NOT NULL,
    value VARCHAR(50) NOT NULL,
    -- e.g. "liked","disliked","selected","ignored"
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_feedback_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_feedback_outfit FOREIGN KEY (outfit_id) REFERENCES outfits(id) ON DELETE CASCADE,
    INDEX idx_feedback_user (user_id),
    INDEX idx_feedback_outfit (outfit_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 12. PREFERENCE_WEIGHTS  (SRS-FR-7.4/7.5/7.6 — APPEND-ONLY audit trail.
--     "Current" weight per factor = latest row per (user_id, factor_name).
--     Never UPDATEd in place — every change is a new INSERT.)
-- ----------------------------------------------------------------------------
CREATE TABLE preference_weights (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    factor_name VARCHAR(50) NOT NULL,
    -- e.g. "color_harmony","comfort"
    weight_value DECIMAL(4, 3) NOT NULL,
    -- e.g. 0.800
    source ENUM('auto', 'manual') NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_weights_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_weights_user_factor_time (user_id, factor_name, created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
-- ----------------------------------------------------------------------------
-- 13. CHAT_HISTORY  (SRS-FR-6.2 — reference only, never a ranking input
--     per FR-6.3; kept separate from outfits/recommendation logic entirely)
-- ----------------------------------------------------------------------------
CREATE TABLE chat_history (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    sender ENUM('user', 'ai') NOT NULL,
    message TEXT NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_chat_user_time (user_id, created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
SET FOREIGN_KEY_CHECKS = 1;
-- ============================================================================
-- End of schema.sql
-- ============================================================================