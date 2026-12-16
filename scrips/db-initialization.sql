BEGIN;

-- Users

CREATE TABLE IF NOT EXISTS users (
    id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username  VARCHAR(200) NOT NULL,
    CONSTRAINT users_username_valid
        CHECK (username = btrim(username) AND char_length(username) BETWEEN 1 AND 200)
);

-- Usernames are unique, case-insensitively
CREATE UNIQUE INDEX IF NOT EXISTS users_username_lower_uq
    ON users (lower(username));

-- Categories

CREATE TABLE IF NOT EXISTS categories (
    id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title  VARCHAR(200) NOT NULL,
    CONSTRAINT categories_title_valid
        CHECK (title = btrim(title) AND char_length(title) BETWEEN 1 AND 200)
);

CREATE UNIQUE INDEX IF NOT EXISTS categories_title_lower_uq
    ON categories (lower(title));


-- Category Budget

CREATE TABLE IF NOT EXISTS category_budgets (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id      BIGINT        NOT NULL REFERENCES users (id)      ON DELETE CASCADE,
    category_id  BIGINT        NOT NULL REFERENCES categories (id) ON DELETE CASCADE,
    budget       NUMERIC(12,2) NOT NULL CHECK (budget > 0),
    CONSTRAINT category_budgets_user_category_uq UNIQUE (user_id, category_id)
);

-- The unique constraint already serves lookups by (user_id, category_id).
-- This one serves "all budgets of a category" and the category cascade delete.
CREATE INDEX IF NOT EXISTS category_budgets_category_idx
    ON category_budgets (category_id);

-- Purchases

CREATE TABLE IF NOT EXISTS purchases (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id       BIGINT        NOT NULL REFERENCES users (id)      ON DELETE CASCADE,
    category_id   BIGINT        NOT NULL REFERENCES categories (id) ON DELETE CASCADE,
    purchased_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
    amount        NUMERIC(12,2) NOT NULL CHECK (amount > 0)
);

-- list_purchases(user_id), ordered by date
CREATE INDEX IF NOT EXISTS purchases_user_date_idx
    ON purchases (user_id, purchased_at, id);

-- list_category(user_id, category_id) and monthly sums per category
CREATE INDEX IF NOT EXISTS purchases_user_category_date_idx
    ON purchases (user_id, category_id, purchased_at);

-- Needed so deleting a category doesn't scan the whole purchases table.
CREATE INDEX IF NOT EXISTS purchases_category_idx
    ON purchases (category_id);
    
COMMIT;