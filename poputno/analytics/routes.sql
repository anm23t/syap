SELECT origin, destination, sum(bookings) AS bookings, sum(trips) AS trips
FROM analytics.routes_daily FINAL
GROUP BY origin, destination
ORDER BY bookings DESC, trips DESC, origin, destination
LIMIT 10
