# Course records

Races held on the same course every year share a name. `course_records(store,
race_name)` gives, for each category, the fastest result time on the result
list (`results.md`) of any race with that name, as a `Record(category,
seconds, runner_id, race_id)`. Keys are category codes in code order.

When two results in a category share the fastest time, the record stays with
the earlier race (by `held_on`, then race id), and within one race with the
runner listed first on the result list.
