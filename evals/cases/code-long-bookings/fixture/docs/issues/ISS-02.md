# ISS-02: opening hours are checked in UTC

Status: open
Type: bug

The venue in Nairn Street runs at UTC+02:00 in summer. A booking from 08:00 to
10:00 local time is refused as outside opening hours, and a booking from 21:00
to 23:00 local is accepted. The check seems to read the hour in UTC. Opening
hours are venue local time, see `availability.md`.
