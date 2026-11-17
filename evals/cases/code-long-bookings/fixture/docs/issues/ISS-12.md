# ISS-12: weekend surcharge on the wrong days

Status: open
Type: bug

Friday evening bookings are charged the weekend surcharge at the Nairn Street
venue, and Sunday evening bookings are not. The surcharge is read from the UTC
date. Also, the surcharge rate in the code does not match `pricing.md`, one
public holiday is missing from the code, and catering is priced as a single
unit whatever the number of heads (see `pricing.md`, extras).
