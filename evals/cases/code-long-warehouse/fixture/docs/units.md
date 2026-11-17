# Units of measure and pack sizes

Stock is counted, allocated, picked, priced and returned in eaches. An each is
the smallest unit we sell: one tin, one bottle, one pack of napkins.

## Packs

Most products also travel in packs:

- An inner pack holds `inner_qty` eaches.
- A case holds `inners_per_case` inner packs. In eaches, a case therefore holds
  `inner_qty` times `inners_per_case`.
- A product without an inner pack has `inner_qty` 1, so its case holds
  `inners_per_case` eaches.

Example: paper napkins `NAP-40` have `inner_qty` 10 and `inners_per_case` 6. One
inner pack is 10 eaches and one case is 60 eaches. Chopped tomatoes `TOM-25`
have no inner pack (`inner_qty` 1) and `inners_per_case` 6, so a case is 6 tins.

## Units on order lines

Customers order in eaches, inner packs or cases. An order line, and a quote
line, names its unit as `EA`, `INNER` or `CASE`. The unit may be written in
upper or lower case and is stored in upper case. A line without a unit is in
`EA`. Any other unit raises `ValidationError`. The quantity must be a positive
whole number of the unit; zero, a negative number or a number that is not a
whole number raises `ValidationError`.

The line keeps the quantity and the unit as ordered. Its `eaches` field is the
quantity times the eaches in one unit: 1 for `EA`, `inner_qty` for `INNER`, and
the eaches in a case (above) for `CASE`. From then on allocation, picking,
shipping, pricing and returns work on eaches.

## Writing pack sizes

Labels and the product list describe a pack as `single` (no packs), `case of N`
(no inner pack, N eaches to a case) or `C x I` (C inner packs of I eaches each).
