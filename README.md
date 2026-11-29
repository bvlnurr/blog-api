# blog-api

Blog API project built with Django and Django REST Framework.

## Features

- Custom User model with email authentication
- Posts
- Categories
- Tags
- Comments

## ERD Diagram

![ERD Diagram](docs/ERD.png)


## Installation

```bash
pip install -r requirements/dev.txt
python3 manage.py migrate
python3 manage.py seed
python3 manage.py createsuperuser
python3 manage.py runserver
```

## Database Seeding

Default: 20 users, 100 posts, 500 comments.

```bash
python3 manage.py seed
```

Custom arguments:

```bash
python3 manage.py seed --users 50 --posts 300 --comments 1500
```

Clear data (except superusers):

```bash
python3 manage.py seed --clear
```

## Admin Screenshots

### Dashboard
![Dashboard](docs/screenshots/Dashboard.png)

### Posts with Filters
![Posts](docs/screenshots/PostsFilter.png)

### Post Edit
![Post Edit](docs/screenshots/PostsEditPage.png)

### Users
![Users](docs/screenshots/Users.png)

### Categories
![Categories](docs/screenshots/Categories.png)

### Comments
![Comments](docs/screenshots/Comments.png)

### Tags
![Tags](docs/screenshots/Tags.png)

## Queries

Run all read-only ORM queries:

```bash
python3 manage.py queries
```

Run a specific query:

```bash
python3 manage.py queries --number 31
```

Show SQL:

```bash
python3 manage.py queries --number 6 --sql
```

Example output:

```text
#6 has_drafts - 1 SQL query
True
```

Queries 40–44 modify the database and run only with `--number`.

Reset test data:

```bash
python3 manage.py seed --clear
```

## Homework 4 — REST API, Redis and Celery

### Features

- User registration and JWT authentication
- User profile retrieval and update
- Categories and tags endpoints
- Post CRUD with permissions
- Pagination and category filtering
- Nested serializers
- Optimized ORM queries
- Redis caching for categories and tags (600 seconds)
- Celery email notifications for new comments
- Console email backend
- Serializer validation mixin

### Blog API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/blog/v1/categories | List categories |
| GET | /api/blog/v1/tags | List tags |
| GET | /api/blog/v1/posts | List published posts |
| POST | /api/blog/v1/posts | Create post |
| GET | /api/blog/v1/posts/{id} | Post details |
| PATCH | /api/blog/v1/posts/{id} | Update post |
| DELETE | /api/blog/v1/posts/{id} | Delete post |
| GET | /api/blog/v1/posts/{id}/comments | List comments |
| POST | /api/blog/v1/posts/{id}/comments | Create comment |

### Authentication

Use the login endpoint to obtain an access token.
For protected endpoints, include the header:

Authorization: Bearer <access_token>

### Redis

Install and start Redis on macOS:

```bash
brew install redis
brew services start redis
redis-cli ping
```

Add to settings/.env:

```env
BLOG_REDIS_URL=redis://localhost:6379/0
```

Categories and tags are cached for 600 seconds.

### Celery

Start the Django server:

```bash
python3 manage.py runserver
```

In a separate terminal, activate the virtual environment
and start the Celery worker:

```bash
source .venv/bin/activate
python3 -m celery -A settings worker --loglevel=info
```

When a user comments on another author's post,
Celery generates an email notification.
Emails are displayed in the worker console.

### Code Quality

```bash
ruff check .
python3 manage.py check
```

### Auth API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/auths/v1/users/register | Register user |
| POST | /api/auths/v1/users/login | Obtain JWT tokens |
| GET | /api/auths/v1/users/me | Get user profile |
| PATCH | /api/auths/v1/users/me | Update user profile |
| POST | /api/auths/v1/token/refresh | Refresh access token |

### How to authenticate

1. Register a user.
2. Send email and password to the login endpoint.
3. Copy the access token from the response.
4. Select Bearer Token in Postman Authorization.
5. Use the refresh endpoint when the access token expires.

### Postman Collection

Import `docs/Django.postman_collection.json` into Postman.

Set the `access_token`, `refresh_token` and `password`
variables before sending requests.