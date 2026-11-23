# Insurance claims

Many animals are insured. The surgery fills in the claim for an appointment and,
for some insurers, is paid by the insurer directly. This lives in the new
module `vetdesk/claims.py`. Policies are kept in the store: add to
`InMemoryStore` whatever it needs for that, keeping the methods listed in
`api.md` as they are.

## Insurers and policies

The surgery deals with exactly these insurers:

| Insurer code | Name |
| --- | --- |
| `PETSHIELD` | PetShield Insurance |
| `HOUNDSURE` | Houndsure |
| `FURWELL` | Furwell Mutual |

A policy belongs to one animal. It has an insurer, a policy number, the first
and last day of cover, an excess (a fixed amount the owner pays on each claim),
a co-payment percentage (a share of the rest that the owner also pays) and a
`direct` flag, true when the insurer pays the surgery directly.

`add_policy` refuses with `ValidationError`: an insurer not in the table, an
empty or blank policy number, a last day of cover before the first, an excess
below 0, and a co-payment percentage that is not a whole number from 0 to 30.
An unknown animal raises `NotFound`.

A policy covers an appointment when the appointment's day is from the policy's
`starts_on` to its `ends_on`, both inclusive. When more than one of the
animal's policies covers the appointment, the one added first is used.

## Working out a claim

A claim is for one appointment with status `completed` and is worked out from
its invoice (`invoices.md`, `prescriptions.md`, `plans.md`) in these steps, in
this order:

1. **Claimable net.** The sum of the amounts of the invoice lines that are not
   routine care. Routine care is the lines with code `VACCINATION`, `NURSE`,
   `RECHECK`, `CLAW`, `MICROCHIP` or `PLAN-COVER`, and every line whose code
   starts with `VAC-`. Every other line is claimable, the discount lines
   `SENIOR` and `PLAN-DISC` included: they lower the claim.
2. **Claimed.** The claimable net plus 20% VAT on it, rounded to a whole penny.
3. **Excess.** The policy's excess, but never more than the claimed amount.
4. **Co-payment.** The policy's co-payment percentage of the claimed amount
   minus the excess, rounded to a whole penny.
5. **Shares.** The insurer pays the claimed amount minus the excess minus the
   co-payment. The owner pays the invoice total minus what the insurer pays.

`claim_for` refuses with `ValidationError` an appointment whose status is not
`completed`, one that no policy of the animal covers, and one whose claimable
net is 0.00 or less. An unknown appointment raises `NotFound`.

## Direct claims and the owner's account

This extends `accounts.md`. When the policy that covers an appointment has
`direct` true and the appointment has a claim (`claim_for` would not refuse
it), the insurer pays its share to the surgery. In `balance` and `aged_debt`
that invoice counts only the owner's share (`owner_pays_pence`), not its total.
Every other invoice counts its total, as before. A claim on a policy that is
not direct changes nothing in the account: the owner pays the surgery and
claims the money back.

## Names

- `Policy(animal_id, insurer, number, starts_on, ends_on, excess_pence,
  copay_percent, direct=False)`, a frozen dataclass.
- `Claim(appointment_id, insurer, number, claimed_pence, excess_pence,
  copay_pence, insurer_pays_pence, owner_pays_pence)`, a frozen dataclass.
  `insurer` and `number` are those of the policy used.
- `add_policy(store, policy) -> Policy`.
- `claim_for(store, appointment_id) -> Claim`.
