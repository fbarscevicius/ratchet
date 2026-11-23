# Owners and animals

## Owners

An owner has an id, a name, a phone number and an optional email address.
`ClinicDesk.add_owner` refuses an empty or blank id or name, and an id that is
already in use, with `ValidationError`.

## Animals

An animal has an id, a name, a species, a date of birth (`born_on`), the id of
its owner and its last recorded weight in grams (`weight_g`, `None` until it is
first weighed). The species is `dog`, `cat` or `rabbit`. Animal ids are unique
across the whole surgery, not per owner.

`ClinicDesk.register` refuses, with `ValidationError`: an empty or blank id or
name, another species, a date of birth after today, a weight that is not a
whole number above 0, and an id that is already in use. An unknown owner raises
`NotFound`.

`ClinicDesk.set_weight(animal_id, weight_g)` records a new weight under the
same rule and returns the updated animal.

## Ages

An animal's age on a day is the number of whole years from its date of birth to
that day (`vetdesk.dates.age_on`). The birthday itself counts: an animal born on
10 March 2018 is 8 on 10 March 2026 and 7 the day before. An animal born on 29
February has its birthday on 1 March in years without a 29 February.
