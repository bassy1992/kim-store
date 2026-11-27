# DigitalOcean Deployment

This repository includes a DigitalOcean App Platform specification at `.do/app.yaml`.
It deploys the Django backend and React frontend as two services.

## Required secrets

Configure these values in DigitalOcean when creating the app:

- `DATABASE_URL`: Railway PostgreSQL connection URL
- `SECRET_KEY`: a strong Django secret key
- `CORS_ALLOWED_ORIGINS`: both the DigitalOcean frontend URL and local frontend URL
- `CSRF_TRUSTED_ORIGINS`: the DigitalOcean frontend URL

For persistent administrator image uploads, also configure a DigitalOcean Spaces bucket:

- `AWS_S3_ENDPOINT_URL`: use your bucket's region endpoint, for example `https://sfo3.digitaloceanspaces.com`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_STORAGE_BUCKET_NAME`
- `AWS_S3_REGION_NAME`: your bucket region, for example `sfo3`
- `AWS_S3_CUSTOM_DOMAIN`: optional Spaces CDN/custom domain

Without the Spaces variables, Django stores uploads in the container filesystem and they may be lost when the backend restarts.

## Deploy

Using the DigitalOcean CLI:

```bash
doctl apps create --spec .do/app.yaml
```

Or open the DigitalOcean control panel, choose **Create > Apps**, and select this repository.
After the first deployment, set the secret environment variables above and redeploy.

Set the backend and frontend URLs in the environment variables after DigitalOcean assigns the app domain:

```text
CORS_ALLOWED_ORIGINS=https://<digital-ocean-app-domain>
CSRF_TRUSTED_ORIGINS=https://<digital-ocean-app-domain>
VITE_API_URL=/api
```

The app specification routes `/api`, `/admin`, `/static`, and `/media` to Django and routes all remaining paths to the frontend.
