# Architecture

## Principle

The system is offline-first: the main product is the mobile app with a local database.
The server is needed only for content updates, advertising and the AI assistant.
The client never depends on the server when reading data.

## Components

| Component | Technologies | Responsibility | Status |
| --- | --- | --- | --- |
| Mobile application | React Native (Expo SDK 58), MapLibre, SQLite (expo-sqlite), TanStack Query | Offline maps, local database, locations, routes, accommodation, favorites, AI chat | Skeleton created, linked to EAS |
| Server API | Python 3.12, Django 5.2, Django REST Framework, GeoDjango | REST API, authorization, sync protocol, geo search, advertising module | Project created |
| Administrative panel | Django Admin with a map (GISModelAdmin) | Entry and moderation of locations, routes, hotels; publication statuses | Default admin running |
| Database | PostgreSQL 16, PostGIS, pgvector | Geodata (points, tracks), record versions, embeddings for AI | Running in Docker |
| Cache and queues | Redis 7, Celery | Response cache, AI rate limits, background import, embeddings | Redis in Docker Compose; Celery planned |
| File storage | MinIO (S3-compatible) | Photos, map packs, GPX files | Planned |
| Tile server | Vector tiles from an OpenStreetMap extract (Geofabrik, Planetiler) | Serving the region map for offline packs | Planned (Stage 2) |
| AI module | RAG: pgvector + LLM API | Answers and routes based on the verified location database | Planned (March) |
| Infrastructure | Docker Compose, nginx, Let's Encrypt, GitHub Actions | Deployment, HTTPS, CI/CD | Docker Compose for local development |
| Testing | pytest, Jest, manual tests in airplane mode | API and sync tests, checks without a network | Planned |

## Repository structure

```
backend/   Django project (config/, later the guide app)
mobile/    Expo / React Native app
infra/     docker-compose.yml, db/Dockerfile, .env.example
docs/      ARCHITECTURE.md, DB.md, API.md, DEPLOY.md
```

## Data flow

1. A moderator enters and publishes content in the admin panel.
2. The app downloads a region: `GET /api/v1/sync/?region=<slug>&since=0`.
3. The data is stored in SQLite; the map pack is downloaded in parallel.
4. When online again, the app requests `since=<cursor>` and receives only the changes.
5. Offline, the app reads only SQLite.