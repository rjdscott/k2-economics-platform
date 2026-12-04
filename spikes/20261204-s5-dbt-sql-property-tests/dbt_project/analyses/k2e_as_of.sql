create or replace macro k2e_as_of(k2e_t, k2e_s) as table
{{ k2e_as_of_sql('obs', 'publishes', 'k2e_t', 'k2e_s') }}
