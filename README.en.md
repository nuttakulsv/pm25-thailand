# Thailand PM2.5 on Grafana

[ภาษาไทย](README.md)

A dashboard for the 180+ air quality stations of Thailand's Pollution Control Department, with history in your own database and optional alerts to LINE. Built from InfluxDB, Telegraf and Grafana. No API key needed.

![PM2.5 dashboard with a station map, a ranked table and hourly lines for Chiang Mai](docs/dashboard.webp)

## Start

```sh
git clone https://github.com/nuttakulsv/pm25-thailand && cd pm25-thailand
./setup.sh
docker compose up -d
```

Open <http://localhost:3000>. The map fills in within seconds, the 7 day history takes a minute or two. To edit, log in as `admin` with `ADMIN_PASSWORD` from `.env`.

For LINE alerts, get a token and a group ID as described in [alertmanager-line](https://github.com/nuttakulsv/alertmanager-line), put `LINE_CHANNEL_ACCESS_TOKEN` and `LINE_TO` in `.env`, and run `docker compose --profile line up -d`. You are told when a province averages above 75 µg/m³, and when no new data has arrived for 3 hours.

## Reading the numbers

- `pm25` in measurement `air` is a **24 hour average**, the one to compare with the Thai standard of 37.5 µg/m³. `pm25_1h` in `air_1h` is hourly and much jumpier.
- Stations that have been silent for 3 hours leave the map.
- Many stations, mostly in Bangkok, publish no hourly history: 112 of 181 did in December 2026.
- Air4Thai's server sends an incomplete TLS chain. The missing Let's Encrypt intermediates are in `certs/`, and verification stays on.

Grafana listens on localhost only. Put a reverse proxy with HTTPS in front before opening it up. Visitors can read all air quality data, and the database account behind the dashboard cannot write or delete, which is covered by a test.

Data belongs to the [Pollution Control Department](http://air4thai.pcd.go.th). This project is not affiliated with it. Code is MIT.
