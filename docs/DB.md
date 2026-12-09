# Database

PostgreSQL 16 with PostGIS (geodata) and pgvector (embeddings for the AI assistant, planned).
All coordinates are stored in WGS 84 (SRID 4326), the system GPS and OpenStreetMap use.
The models live in `backend/guide/models.py`.

## Entity relationships

```mermaid
erDiagram
    REGION ||--o{ LOCATION : contains
    REGION ||--o{ ROUTE : contains
    REGION ||--o{ HOTEL : contains
    ROUTE ||--o{ ROUTESTOP : "has stops"
    LOCATION ||--o{ ROUTESTOP : "is a stop of"
    LOCATION |o--o{ HOTEL : "nearest to"

    REGION {
        int id PK
        string slug UK
        string name
        multipolygon boundary
        string map_pack_url
        int map_pack_version
    }
    LOCATION {
        int id PK
        int region_id FK
        string name
        string name_ru
        string category
        text description
        text description_ru
        point point
        int elevation_m
        string source
        string license
        string status
        bigint rev
        datetime deleted_at
        datetime updated_at
    }
    ROUTE {
        int id PK
        int region_id FK
        string name
        string name_ru
        text description
        text description_ru
        linestring track
        string difficulty
        decimal length_km
        decimal duration_h
        int ascent_m
        string status
        bigint rev
        datetime deleted_at
        datetime updated_at
    }
    ROUTESTOP {
        int id PK
        int route_id FK
        int location_id FK
        int order
    }
    HOTEL {
        int id PK
        int region_id FK
        int nearest_location_id FK
        string name
        point point
        string phone
        string website
        int price_from_kgs
        boolean is_sponsored
        date sponsored_until
        string status
        bigint rev
        datetime deleted_at
        datetime updated_at
    }
```

## Entities

| Entity | Purpose | Key fields |
| --- | --- | --- |
| Region | Unit the user downloads | `slug` (used in the sync URL), `boundary` (MultiPolygon), `map_pack_url` and `map_pack_version` of the offline map |
| Location | Attractions and natural objects: peaks, passes, lakes, gorges, waterfalls, viewpoints, settlements | `point`, `category`, `elevation_m`, texts in English and Russian, `source` and `license` of the content |
| Route | Hiking or travel route | `track` (LineString), `difficulty` (easy, medium, hard), `length_km`, `duration_h`, `ascent_m` |
| RouteStop | Ordered locations along a route | `route`, `location`, `order` (unique within a route) |
| Hotel | Accommodation and the advertising model | `point`, contacts, `price_from_kgs`, `is_sponsored`, `sponsored_until`, `nearest_location` |

Texts: `name` and `description` are in English (required); `name_ru` and `description_ru` hold an optional Russian translation. The app shows English when the translation is missing.

## Synchronization fields

Location, Route and Hotel inherit these fields from the abstract `SyncedModel`:

| Field | Meaning |
| --- | --- |
| `status` | `draft` or `published`. Only published records reach the phone |
| `rev` | Revision number. Set on every save from the global PostgreSQL sequence `guide_rev_seq`, so a newer change always has a larger number |
| `deleted_at` | Soft delete: the record is kept in the database and reported to the phone as deleted |
| `updated_at` | Time of the last change, for the admin panel |

The sequence `guide_rev_seq` is created by migration `0002_rev_sequence`.

## Sync endpoint

`GET /api/v1/sync/?region=<slug>&since=<cursor>`

1. The first download uses `since=0` and returns every published record of the region.
2. The response contains `changed` (records to insert or update), `deleted` (ids to remove: deleted or unpublished records) and a new `cursor`.
3. The app stores the cursor and sends it as `since` next time, so it receives only what changed after that point.
4. Content flows only from the server to the phone, so there are no editing conflicts.

The behaviour is covered by tests in `backend/guide/tests.py`: first download, changes only, deleted records, drafts never sent, unknown region.

## Planned entities

| Entity | Purpose | When |
| --- | --- | --- |
| User, Favorite | Registration and favorites synced back to the server ("last write wins") | February |
| ImportJob | Log of data imports from OpenStreetMap, Wikidata and Wikivoyage | January |
| LocationEmbedding | Vector of a location description (pgvector) for AI search | March |
