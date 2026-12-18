SELECT day, sum(trips) AS trips, sum(bookings) AS bookings, sum(cancelled) AS cancelled
FROM analytics.routes_daily FINAL
WHERE day >= toDate(now('Europe/Moscow')) - 6
GROUP BY day
ORDER BY day
