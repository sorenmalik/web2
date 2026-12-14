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

### Render Free and Supabase Free

The Render Blueprint in `render.yaml` provisions one free Docker web service. It uses the Supabase database and bucket, so a Render restart can rebuild the container without losing messages or uploads.

1. Create a free Supabase project. Use the IPv4-compatible **Session pooler** PostgreSQL URI on port 5432 for `DATABASE_URL`. Django creates its tables in the `web2` schema. Keep that schema out of Supabase's exposed Data API schemas. The portfolio reads the database directly from Django.
2. Create a **private** bucket named `web2-media` and generate S3 credentials for this project. Use the endpoint and region reported by Supabase. Add the endpoint, region, access key and secret in the Render deployment environment, as listed in the Blueprint. The free upload profile limits each video to 47 MiB.
3. Generate a 32-byte setup token and its SHA-256 digest in a trusted terminal. Store the digest as `OWNER_SETUP_DIGEST` in Render. Keep the original token for the owner setup link. Render generates the Django secret independently.

   ```sh
   python -c 'import hashlib, secrets; t=secrets.token_urlsafe(32); print("Private token", t); print("Deployment digest", hashlib.sha256(t.encode()).hexdigest())'
   ```

4. Deploy from the GitHub repository as a Render Blueprint. Once the health check is green, open `https://YOUR_RENDER_HOST/admin/setup/#PRIVATE_TOKEN` to choose the owner account. The invitation is single-use and lasts 48 hours from the first successful seed. After creating the owner, remove the digest from Render's environment. Keep database credentials and storage keys in the hosting settings.
5. Use the published Render hostname in the GitHub Pages build below. Render Free suspends inactive services. Expect a delay on the first API request while Django starts. The public portfolio keeps its static content available during a startup or backend outage.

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

Back up the database and uploads together to protected storage. Create a database dump with `docker compose exec -T db pg_dump -U web2 -d web2 -Fc`, copy the uploads volume, and test restoration on a separate stack. Uploads are currently stored on the host's volume.

## Verify

```sh
docker compose exec web python manage.py test portfolio contact
npm ci
node tests/backend.mjs
```

Use the browser test against a local stack with email disabled. It checks the sign-in form and portrait, all 12 connected pages, the gallery, the mobile contact form and fallback content. It creates one test message in the local inbox.
