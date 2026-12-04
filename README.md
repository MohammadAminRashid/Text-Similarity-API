# Text Similarity API

A FastAPI service that ingests Persian and English posts, groups similar text, and stores the result of each analysis in PostgreSQL.

## Setup

| Requirement | Version or tool |
| --- | --- |
| Python | 3.12+ |
| Database | PostgreSQL 17 in Docker |
| Shell | PowerShell |

Start Docker Desktop. If you already have a PostgreSQL container for this project, start it and use its connection URL. For a fresh setup, run:

```powershell
docker run -d --name text-similarity-db -e POSTGRES_USER=project_user -e POSTGRES_PASSWORD=dev-password -e POSTGRES_DB=text_similarity -p 127.0.0.1:5433:5432 -v text-similarity-pgdata:/var/lib/postgresql/data public.ecr.aws/docker/library/postgres:17-alpine
docker exec text-similarity-db pg_isready -U project_user -d text_similarity
```

Once PostgreSQL reports `accepting connections`, run these commands from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DATABASE_URL = 'postgresql://project_user:dev-password@127.0.0.1:5433/text_similarity'
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

Open [Swagger UI](http://127.0.0.1:8000/docs). The app creates its tables at startup.

## API

Base URL: `http://127.0.0.1:8000`. Use **Try it out** in Swagger UI to send the requests below. The example IDs assume an empty database. Use the actual IDs returned by your API.

| Method and path | Example | Success |
| --- | --- | --- |
| `POST /posts/batch` | Send a JSON object with a `records` array. | `200 OK` with `inserted` and `duplicates`. |
| `GET /posts` | `/posts?platform=telegram&from=2026-12-04T10:30:00Z` | `200 OK` with a filtered page of posts. |
| `GET /posts/{post_id}` | `/posts/1` | `200 OK` with one post. |
| `POST /analyses` | Send `{"threshold": 0.6}`. | `201 Created` with the run ID and status. |
| `GET /analyses` | `/analyses?limit=5` | `200 OK` with a page of run summaries. |
| `GET /analyses/{analysis_id}` | `/analyses/1` | `200 OK` with the saved status and result. |

### Ingest posts

Send this JSON to `POST /posts/batch`:

```json
{
  "records": [
    {"platform": "telegram", "external_id": "example-1", "text": "heavy rain in Tehran", "created_at": "2026-12-04T10:30:00Z"},
    {"platform": "telegram", "external_id": "example-2", "text": "heavy rain in Tehran today", "created_at": "2026-12-04T10:31:00Z"}
  ]
}
```

| Request | Expected response |
| --- | --- |
| Send the batch for the first time. | `{"inserted": 2, "duplicates": 0}` |
| Resend the same batch. | `{"inserted": 0, "duplicates": 2}` |
| Resend an existing `platform` and `external_id` with changed text or publication time. | `409 Conflict`. The entire batch is rolled back. |

### Filter and paginate posts

`GET /posts` accepts optional query parameters. When combined, a post must match all supplied filters. Date filters apply to the post's publication time (`created_at`).

| Parameter | Meaning | Example |
| --- | --- | --- |
| `platform` | Match one source. | `GET /posts?platform=telegram` |
| `from` | Include posts published at or after this time. | `GET /posts?from=2026-12-04T10:30:00Z` |
| `to` | Include posts published before this time. | `GET /posts?to=2026-12-04T11:00:00Z` |
| `limit` | Set the page size. Default: 50. Range: 1 to 200. | `GET /posts?limit=1` |
| `after_id` | Return posts with IDs greater than this cursor. | `GET /posts?after_id=1` |

Use timestamps with a timezone. A `from` value later than `to` returns `422`.

For Telegram posts published in this window, request one result per page:

```http
GET /posts?platform=telegram&from=2026-12-04T10:30:00Z&to=2026-12-04T11:00:00Z&limit=1
```

Example response:

```json
{
  "items": [
    {"id": 1, "platform": "telegram", "external_id": "example-1", "text": "heavy rain in Tehran", "created_at": "2026-12-04T10:30:00Z"}
  ],
  "next_after_id": 1
}
```

To fetch the next page, keep the same filters and append `&after_id=1`. Both list endpoints use `next_after_id: null` for the last page. `GET /posts/1` returns the post object itself.

### Run and read analyses

Send `{"threshold": 0.6}` to `POST /analyses`. The threshold ranges from `0` to `1`. A pair is accepted when its score meets or exceeds the threshold. This request waits for the analysis to finish and returns a response such as `{"id": 1, "status": "succeeded"}`.

Use `GET /analyses/1` to retrieve that run. Example response, with timestamps omitted for brevity:

```json
{
  "id": 1,
  "threshold": 0.6,
  "status": "succeeded",
  "input_count": 2,
  "unmatched_count": 0,
  "groups": [{"id": 1, "member_ids": [1, 2]}]
}
```

`member_ids` contains internal post IDs. `GET /analyses?limit=5` returns run summaries under `items`, plus `next_after_id`. Each summary includes the run ID, threshold, and status.

| Status | When to expect it |
| --- | --- |
| `404 Not Found` | The requested post or analysis ID does not exist. |
| `409 Conflict` | A batch reuses an existing post key with different content or publication time. |
| `422 Unprocessable Entity` | The request fails validation, such as a missing timezone or a threshold above `1`. |
| `500 Internal Server Error` | An analysis fails during execution. If the response includes an analysis ID, fetch that run to check its status. |

## Demo

Start with an empty database. In Swagger UI, use **Try it out** to run these requests:

| Step | Action | Expected result |
| --- | --- | --- |
| 1 | Send `examples/initial.json` to `POST /posts/batch`. | The initial posts are inserted. Resending the file counts them as duplicates. |
| 2 | Run an analysis with threshold `0.6` and fetch it by ID. | Similar posts appear in groups. |
| 3 | Send `examples/late.json`, then run another analysis with threshold `0.6`. | The new analysis includes the late arrivals. |
| 4 | Fetch the first analysis again. | Its saved result is unchanged. |

## Tests

With PostgreSQL running and `DATABASE_URL` set in the current shell:

```powershell
$env:TEST_DATABASE_URL = $env:DATABASE_URL
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
