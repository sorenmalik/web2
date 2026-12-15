# Portfolio backend

## Run with PostgreSQL

Copy `.env.example` to `.env` and protect it with `chmod 600 .env`. Fill `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD` with distinct random values. Each can be generated with `openssl rand -hex 32`. Keep the file outside version control.

```sh
docker compose up -d --build --wait
docker compose exec web python manage.py create_owner_link
```

Open the connected portfolio at http://localhost:8008/ and the staff dashboard at http://localhost:8008/admin/. Open the private setup link from the command and choose a username, email and password. The link lasts 48 hours and expires immediately after account creation. Later sign-ins use the username and password. If you already have an administrator account, use your existing credentials.

The owner can grant staff access through **Users** and **Groups**. Additional users' email addresses are required when creating them in the admin. Use `docker compose exec web python manage.py changepassword YOUR_USERNAME` from a trusted terminal if you forget the password.

Compose runs migrations and imports the portfolio on the first start. Later starts preserve edits. The `postgres` volume holds the database and the `uploads` volume holds uploaded assets. The frontend loads published entries from `GET /api/content/` with a static copy available if the API is down. The contact form sends JSON to `POST /api/contact/`. Submissions go to the staff inbox. Each client can attempt five submissions per ten-minute window.

## Deploy

### Public Linux host

Use a Linux host with Docker Compose 2.24 or newer. Point a hostname at that host and allow inbound HTTP and HTTPS on ports 80 and 443. Keep the database and application ports on the Docker network. Generate the server's own `.env` credentials and set `BACKEND_HOST` to the hostname without a scheme.

```sh
docker compose -f docker-compose.yml -f deploy/compose.https.yml up -d --build --wait
docker compose -f docker-compose.yml -f deploy/compose.https.yml exec web python manage.py create_owner_link --origin https://YOUR_BACKEND
```

The HTTPS overlay uses Caddy for certificates and redirects. It sets the client IP behind the proxy, enables secure cookies and allows requests from the existing GitHub Pages origin. If you need to restore an existing admin account and messages, transfer the database and uploads privately before issuing a new owner link.

### Vercel Hobby and Supabase Free

`vercel.json` builds the 12-page portfolio into `dist/` and serves its assets from the CDN. `api/index.py` exposes the existing Django application for `/api/`, `/admin/` and `/uploads/`. Authentication, sessions, contact messages and uploads persist in the private Supabase `web2` PostgreSQL schema. No application state is stored on the function filesystem.

Import the repository into a Vercel **Hobby** account, use the repository root and Node 24. Do not enable paid services. Set these variables privately for **Production** in Vercel:

- `DATABASE_URL`: the Supabase **Session pooler** URI for the restricted `web2_runtime` login. Copy its hostname from Supabase Connect; it cannot be inferred from the region. Use port 5432, TLS, and username `web2_runtime.PROJECT_REF`. Session mode is required by the application's schema and migration locks. Connections close after each function request.
- `POSTGRES_SCHEMA=web2`, `POSTGRES_SSLMODE=require`, `MEDIA_DATABASE_STORAGE=1`.
- `DJANGO_SECRET_KEY`: at least 50 random characters, or `DJANGO_SECRET_SEED`: base64-encoded random bytes. Keep stable across releases.
- `OWNER_SETUP_DIGEST`: SHA-256 digest of a private random initial setup token. After deploying, open `https://YOUR_SITE/admin/setup/#PRIVATE_TOKEN`. This one-use link lasts 48 hours; subsequent logins use the owner's chosen username and password. No email verification code is needed.
- `HTTPS_ONLY=1`, `FRONTEND_URL=/`, `CORS_ORIGINS=https://sorenmalik.github.io` if retaining the Pages frontend.

Vercel supplies `VERCEL`, `VERCEL_ENV`, `VERCEL_URL` and `VERCEL_PROJECT_PRODUCTION_URL`. Do not set `DJANGO_DEBUG=1` or `TRUST_PROXY=1` on Vercel. Production builds migrate and seed the database once, under a PostgreSQL advisory lock. Requests never run migrations. Preview builds do not migrate production data; provision a separate database and secrets before using a connected preview.

Vercel Functions limit request and response payloads to 4.5 MB. The dashboard limits each uploaded image, PDF or video to **3 MiB**, with a browser check for **3.8 MiB combined per save** and a **4 MiB** server boundary. Existing bundled videos use the CDN. For large new videos, use the work's external URL field or the Hugging Face backend below. The database upload quota remains 250 MiB. Vercel Hobby also has invocation, CPU and transfer quotas; no paid upgrade is configured.

A GitHub integration installed in **Vercel** is needed for automatic deployments on push. Connecting both services to ChatGPT does not itself install that integration. Direct file deployments can publish the same source without it; they do not establish automatic Git deployments.

### Hugging Face Spaces fallback for larger uploads

`deploy/Dockerfile.huggingface` runs the complete Django app and frontend on port **7860**, as UID 1000. In a free CPU Docker Space, use that file as the Space's root `Dockerfile` and sync this repository's other files. In the Space README metadata set `sdk: docker` and `app_port: 7860`. A GitHub push alone does not create or publish a Space.

Configure the same Supabase and Django secrets in Space settings, `ALLOWED_HOSTS=YOUR_SPACE.hf.space`, `CSRF_TRUSTED_ORIGINS=https://YOUR_SPACE.hf.space`, `HTTPS_ONLY=1`, `SECURE_PROXY_HTTPS=1`, `MEDIA_DATABASE_STORAGE=1`, and `FRONTEND_URL=https://YOUR_VERCEL_SITE/`. Do not set `VERCEL`. If using the Vercel frontend with this backend, set `API_BASE_URL=https://YOUR_SPACE.hf.space/api/` at build time and add the exact frontend origin to the backend's `CORS_ORIGINS`. The database-backed backend accepts videos up to 47 MiB; free Spaces can sleep and their local disks are ephemeral. Back up Supabase. This fallback has no dependency on paid persistent disks.

Do not serve the same database concurrently with mismatched migration versions. Disable the Vercel API if you switch production backend hosts. Direct S3 storage is also supported through the private `MEDIA_S3_*` settings when a bucket has been provisioned separately.

### Connect the existing GitHub Pages site

Verify `https://YOUR_BACKEND/api/health/` and `https://YOUR_BACKEND/api/content/` first. The frontend's exact origin belongs in `CORS_ORIGINS` when you use a different host configuration. Verify the preflight for the form, which needs permission to send JSON.

```sh
curl --fail --silent --show-error --include -X OPTIONS \
  -H 'Origin: https://sorenmalik.github.io' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: content-type' \
  https://YOUR_BACKEND/api/contact/
API_BASE_URL=https://YOUR_BACKEND/api/ npm run pages
```

Check the allowed origin and POST method in the preflight response. Commit the generated root HTML and bundles to `main`, which is the Pages publishing source. Later profile edits and uploads use the live backend. Builds without `API_BASE_URL` run independently.

Leaving `CONTACT_NOTIFY_TO` empty disables email. To enable Resend or another SMTP provider, configure the recipient, SMTP host, port, user, password and verified sender address. If delivery fails, the inbox retains the message. Schedule `python manage.py retry_contact_notifications --limit 50` as needed.

Back up the database and uploads together to protected storage. Create a database dump with `docker compose exec -T db pg_dump -U web2 -d web2 -Fc`, copy the uploads volume, and test restoration on a separate stack. On Vercel or a Space with `MEDIA_DATABASE_STORAGE=1`, the database backup includes uploads; Docker Compose uses a separate uploads volume.

## Verify

```sh
docker compose exec web python manage.py test portfolio contact
npm ci
node tests/backend.mjs
```

Use the browser test against a local stack with email disabled. It checks the sign-in form and portrait, all 12 connected pages, the gallery, the mobile contact form and fallback content. It creates one test message in the local inbox.
