CREATE TABLE IF NOT EXISTS analytics.routes_daily (
    day Date,
    origin String,
    destination String,
    trips UInt64,
    bookings UInt64,
    cancelled UInt64,
    seats_added UInt64,
    seats_released UInt64,
    events UInt64,
    version UInt64
) ENGINE = ReplacingMergeTree(version)
ORDER BY (day, origin, destination)
