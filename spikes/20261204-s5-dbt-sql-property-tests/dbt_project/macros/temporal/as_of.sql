{#
  Prototype of the as_of(T, S) temporal macro, DESIGN.md section 6.4.
  observations: relation with series_key, period_start, vintage_from,
    vintage_seq, publish_id, row_kind, value.
  publishes: the ledger, with publish_id and published_at.
  t, s: SQL expressions for the vintage instant T and the system instant S.
  Run mutants in run.py patch the exact strings marked below; keep them unique.
#}
{% macro k2e_as_of_sql(observations, publishes, t, s) %}
with ledgered as (
    -- Definition 1: a row without a ledger row is invisible to every query.
    select
        o.series_key, o.period_start, o.vintage_from, o.vintage_seq,
        o.publish_id, o.row_kind, o.value,
        p.published_at as system_from
    from {{ observations }} as o
    inner join {{ publishes }} as p on p.publish_id = o.publish_id
),
with_system_to as (
    -- Definition 2: system_to is the next publish of the same fact.
    select
        *,
        lead(system_from) over (
            partition by series_key, period_start, vintage_from, vintage_seq
            order by system_from
        ) as system_to
    from ledgered
),
system_slice as (
    -- Definition 3: visible at S, not superseded at S, retracted facts removed.
    select *
    from with_system_to
    where system_from <= {{ s }}
      and (system_to is null or system_to > {{ s }})
      and row_kind <> 'retracted'
),
with_vintage_to as (
    -- Definition 4: vintage_to over value and withdrawn rows of the slice.
    select
        *,
        lead(vintage_from) over (
            partition by series_key, period_start
            order by vintage_from, vintage_seq
        ) as vintage_to
    from system_slice
)
-- Definition 5: as of (T, S) keeps value rows only.
select
    series_key, period_start, vintage_from, vintage_seq, publish_id, value,
    system_from, system_to, vintage_to
from with_vintage_to
where vintage_from <= {{ t }}
  and (vintage_to is null or vintage_to > {{ t }})
  and row_kind = 'value'
{% endmacro %}
