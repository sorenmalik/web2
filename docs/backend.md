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

For a deployment on one domain, place the stack behind an HTTPS reverse proxy. Keep the container port bound to loopback, set `ALLOWED_HOSTS` to the site hostname, and set `HTTPS_ONLY=1` and `TRUST_PROXY=1`. Configure the proxy to overwrite `X-Forwarded-Proto` with the verified scheme and `X-Real-IP` with the verified client address. Allow request bodies up to 110 MiB for the admin and configure timeouts to accommodate uploads. Use `create_owner_link --origin https://YOUR_BACKEND` to create the first account on the actual host. Run `docker compose exec web python manage.py check --deploy` and review the domain's subdomain HSTS and preload policy.

For a separate frontend, configure its exact HTTPS origin in the backend's `CORS_ORIGINS` and its full site URL in `FRONTEND_URL`. Build with `API_BASE_URL=https://YOUR_BACKEND/api/ npm run pages` to publish the connected site through GitHub Pages. Builds without `API_BASE_URL` run independently.

Leaving `CONTACT_NOTIFY_TO` empty disables email. To enable Resend or another SMTP provider, configure the recipient, SMTP host, port, user, password and verified sender address. If delivery fails, the inbox retains the message. Schedule `python manage.py retry_contact_notifications --limit 50` as needed.

Back up the database and uploads together to protected storage. Create a database dump with `docker compose exec -T db pg_dump -U web2 -d web2 -Fc`, copy the uploads volume, and test restoration on a separate stack. Uploads are currently stored on the host's volume.

## Verify

```sh
docker compose exec web python manage.py test portfolio contact
npm ci
node tests/backend.mjs
```

Use the browser test against a local stack with email disabled. It checks the sign-in form and portrait, all 12 connected pages, the gallery, the mobile contact form and fallback content. It creates one test message in the local inbox.
