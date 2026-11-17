# ISS-11: VAT does not match the finance sheet

Status: open
Type: bug

Invoice VAT is a few pence off the finance team's calculation, and catering is
taxed. See `invoicing.md`, section "Tax". Invoice numbers also have four digits
and take the year from UTC; section "Numbering" has the rule.
