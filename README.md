# apisync

A small Python library for pulling data from REST APIs **concurrently**, without
writing the `asyncio` / `aiohttp` boilerplate each time.

You describe *what* to fetch (one URL with a varying query parameter, or a list of
URLs), and apisync runs the requests in parallel with a concurrency limit, collects
the responses, and hands them back as a list or a pandas DataFrame.

```
 params / URLs ──► Engine (aiohttp + semaphore) ──► Output (collect, flatten) ──► Parser (list / DataFrame)
```

## Why

Ingesting from paginated or ID-based APIs is a common first step in a data
pipeline. Doing it sequentially is slow; doing it with raw `asyncio` means
repeating the same session, semaphore and locking code in every project.
apisync wraps that into three pluggable pieces:

| Piece      | What it does                                                    | Available now                  |
|------------|-----------------------------------------------------------------|--------------------------------|
| **Engine** | Builds and runs the HTTP requests with bounded concurrency      | `rest`, `multi_rest`           |
| **Output** | Collects responses, flattens lists, extracts nested JSON keys   | `list`                         |
| **Parser** | Shapes the collected data for the caller                        | `dummy`, `json`, `pandas`      |

Each piece has an abstract base class (`BasicEngine`, `BasicOutput`,
`BasicParser`), so you can add your own.

## Install

```sh
git clone https://github.com/rv-solomasov/apisync.git
cd apisync
pip install aiohttp pandas
```

## Usage

### One endpoint, many parameter values (`rest`)

Fetch `/objects?id=1`, `/objects?id=2`, `/objects?id=3` concurrently:

```python
from apisync import create_pull

pull = create_pull(
    api_type="rest",
    output_type="list",
    parser_type="pandas",          # get a DataFrame back
    response_type="json",
    engine_kwargs={
        "static_url": "https://api.restful-api.dev/objects",
        "param_name": "id",
        "param_range": [1, 2, 3],
        "concurrency": 5,          # max requests in flight
    },
)

pull.execute()
df = pull.show()
print(df.head())
```

### A list of full URLs (`multi_rest`)

Useful when every request has a different path, or needs headers:

```python
pull = create_pull(
    api_type="multi_rest",
    output_type="list",
    parser_type="dummy",
    response_type="json",
    engine_kwargs={
        "url_list": [f"https://api.example.com/items/{i}" for i in range(100)],
        "concurrency": 10,
        "request_kwargs": {"headers": {"Authorization": "Bearer <token>"}},
    },
    output_kwargs={"json_searchpath": ["data", "items"]},  # take response["data"]["items"]
)
```

`json_searchpath` lets you dig into a nested JSON response before the records
are collected.

## Project layout

```
apisync/
├── __init__.py        # create_pull(): wires engine + output + parser together
├── engines/engines.py # RestEngine, MultiRestEngine
├── outputs/outputs.py # ListOutput
└── parsers/parsers.py # DummyParser, JSONParser, PandasParser
example.py             # runnable example
```

## Tests

With the dependencies above installed, run the offline regression suite:

```sh
python -m unittest discover -s tests -v
```

## Roadmap

- File (CSV / JSON) and database outputs
- Retries with backoff and handling of non-200 responses
- Packaging (`pyproject.toml`) and tests

## License

Apache 2.0
