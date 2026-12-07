# Examples

These examples use the HTTP API of the loan origination system with no screen.

## Start the server

Load the reference data and the seed scenarios into a database, then start the API. Run each command from the
root of the repository.

```text
python3 scripts/dev.py los load
python3 scripts/dev.py los serve-api
```

The server listens on `http://127.0.0.1:8000`. Use `--db`, `--host` and `--port` to change the defaults.
The API is under `/api/v1`. The list of operations is at `/api/v1/operations`.

## Run the client

`headless_client.py` uses the standard library only. It reads the system, lists the operations, takes an
application, adds a party and reads the deadlines. It prints one line for each call.

```text
python3 examples/headless_client.py --url http://127.0.0.1:8000 --user u-officer
```

`--user` is the ID of a demonstration user. The client sends it in the header `X-LOS-User`. The user must have the
role `loan_officer` to take an application.

## The same first call with curl

```text
curl -s -X POST http://127.0.0.1:8000/api/v1/applications -H 'X-LOS-User: u-officer' -H 'Content-Type: application/json' -d '{"channel": "in_person"}'
```

## A whole loan

The test `tests/api/test_headless_scenario.py` takes one consumer rural home loan from the first contact to a
booked loan. It uses HTTP calls to the API only.
