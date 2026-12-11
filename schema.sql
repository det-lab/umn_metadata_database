-- UMN runs metadata database (PostgreSQL 14+)
-- Tables follow the ER diagram, with these changes:
--   * metadata.source_config_id  -> primary_source_config_id
--   * metadata.secondary_source_config_id added right after it (integer[] so a row can list
--     more than one secondary source, e.g. {3,6}; every element must exist in source_config)
--   * metadata.trigger (text) added after number_of_files
--   * metadata.setup (text) added as the last column
--   * metadata.bias is text (values such as '+50', '-197.3', '50-60-50')
--   * metadata.timestamp is timestamp; date-only entries are stored at 00:00:00
--   * "duration(min)" is named duration_min and "Bias" is bias, so no quoted identifiers are needed
--   * source_config.x / y are numeric and measured in mm (the data has 0.03 and 0.2, not integers)

BEGIN;

DROP TABLE IF EXISTS metadata CASCADE;
DROP TABLE IF EXISTS run_context CASCADE;
DROP TABLE IF EXISTS trigger_config CASCADE;
DROP TABLE IF EXISTS shield_config CASCADE;
DROP TABLE IF EXISTS source_config CASCADE;
DROP FUNCTION IF EXISTS check_secondary_sources() CASCADE;

CREATE TABLE source_config (
    source_config_id integer PRIMARY KEY,
    source           text    NOT NULL,
    x                numeric,
    y                numeric,
    description      text,
    configuration    jsonb
);

CREATE TABLE shield_config (
    shield_config_id integer PRIMARY KEY,
    configuration    jsonb,
    description      text
);

CREATE TABLE trigger_config (
    trigger_config_id integer PRIMARY KEY,
    configuration     jsonb,
    description       text,
    wiring_scheme     jsonb
);

CREATE TABLE run_context (
    run_number  integer PRIMARY KEY,
    run_summary text,
    image_links text[] NOT NULL DEFAULT '{}'
);

CREATE TABLE metadata (
    series                      text PRIMARY KEY,
    run_number                  integer NOT NULL REFERENCES run_context (run_number),
    primary_source_config_id    integer REFERENCES source_config (source_config_id),
    secondary_source_config_id  integer[] NOT NULL DEFAULT '{6}',
    shield_config_id            integer REFERENCES shield_config (shield_config_id),
    trigger_config_id           integer REFERENCES trigger_config (trigger_config_id),
    duration_min                integer,
    number_of_files             integer,
    trigger                     text,
    bias                        text,
    notes                       text,
    timestamp                   timestamp,
    num_physics_triggers        integer,
    num_random_triggers         integer,
    num_unknown_triggers        integer,
    run_diary                   text,
    setup                       text
);

CREATE INDEX metadata_run_number_idx     ON metadata (run_number);
CREATE INDEX metadata_primary_source_idx ON metadata (primary_source_config_id);
CREATE INDEX metadata_secondary_src_idx  ON metadata USING gin (secondary_source_config_id);
CREATE INDEX metadata_shield_idx         ON metadata (shield_config_id);
CREATE INDEX metadata_trigger_cfg_idx    ON metadata (trigger_config_id);
CREATE INDEX metadata_timestamp_idx      ON metadata (timestamp);

-- Postgres cannot declare a foreign key on array elements, so this trigger enforces it:
-- every id in secondary_source_config_id must exist in source_config.
CREATE FUNCTION check_secondary_sources() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    missing integer[];
BEGIN
    SELECT array_agg(s) INTO missing
    FROM unnest(NEW.secondary_source_config_id) AS s
    WHERE NOT EXISTS (SELECT 1 FROM source_config sc WHERE sc.source_config_id = s);
    IF missing IS NOT NULL THEN
        RAISE EXCEPTION 'secondary_source_config_id contains unknown source_config_id(s): %', missing
            USING ERRCODE = 'foreign_key_violation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER metadata_check_secondary_sources
    BEFORE INSERT OR UPDATE OF secondary_source_config_id ON metadata
    FOR EACH ROW EXECUTE FUNCTION check_secondary_sources();

COMMIT;
