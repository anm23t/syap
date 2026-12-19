SELECT sum(trips) AS trips, sum(bookings) AS bookings,
       sum(cancelled) AS cancelled, sum(events) AS events,
       sum(seats_added) AS seats_added, sum(seats_released) AS seats_released
FROM analytics.routes_daily FINAL
