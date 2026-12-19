CREATE TABLE users (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    login varchar(32) NOT NULL UNIQUE CHECK (login = lower(login)),
    name varchar(50) NOT NULL CHECK (length(trim(name)) > 0),
    password_hash text,  -- NULL у демонстрационных водителей без входа
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE sessions (
    token_hash char(64) PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);

CREATE TABLE trips (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    driver_id bigint NOT NULL REFERENCES users(id),
    origin varchar(60) NOT NULL,
    destination varchar(60) NOT NULL,
    departure timestamptz NOT NULL,
    capacity smallint NOT NULL CHECK (capacity BETWEEN 1 AND 8),
    price integer NOT NULL CHECK (price BETWEEN 0 AND 100000),
    cancelled_at timestamptz,
    CHECK (length(trim(origin)) > 0 AND length(trim(destination)) > 0),
    CHECK (lower(trim(origin)) <> lower(trim(destination)))
);

CREATE TABLE bookings (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trip_id bigint NOT NULL REFERENCES trips(id),
    passenger_id bigint NOT NULL REFERENCES users(id),
    seats smallint NOT NULL CHECK (seats BETWEEN 1 AND 8),
    created_at timestamptz NOT NULL DEFAULT now(),
    cancelled_at timestamptz
);

CREATE UNIQUE INDEX one_active_booking ON bookings(trip_id, passenger_id)
    WHERE cancelled_at IS NULL;
CREATE INDEX upcoming_trips ON trips(departure) WHERE cancelled_at IS NULL;
CREATE INDEX passenger_bookings ON bookings(passenger_id) WHERE cancelled_at IS NULL;

CREATE TABLE outbox (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id uuid UNIQUE NOT NULL,
    payload jsonb NOT NULL,
    sent_at timestamptz
);
CREATE INDEX pending_events ON outbox(id) WHERE sent_at IS NULL;

CREATE TABLE analytics_inbox (
    event_id uuid PRIMARY KEY,
    payload jsonb NOT NULL,
    received_at timestamptz NOT NULL DEFAULT now()
);
