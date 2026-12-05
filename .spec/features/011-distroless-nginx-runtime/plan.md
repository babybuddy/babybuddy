# Implementation Plan

1. **Inventory:** compare the configuration persisted in the volume with the
   LinuxServer 2.8.0 image, identify listeners, certificates, uploads, redirects and
   customizations. Record differences and do not edit the original volume.
2. **Runtime:** include Nginx and its library tree in distroless, retain
   Python bootstrap and add supervision/readiness for the three processes.
3. **Routing:** Nginx serves Nuxt/static and forwards Django to loopback;
   preserve classic routes and media protection. Remove site-serving
   responsibilities from WhiteNoise only in this validated implementation.
4. **Protocol:** interpret HTTPS for TCP peers in 10.0.0.0/8 in Nginx, normalize
   the headers sent to Gunicorn, and retain CSRF and authentication.
5. **Compatibility:** validate migration on a copy of the existing volume and on a
   synthetic PostgreSQL installation. Preserve the key, photos, records and password
   hashes. Do not write to the installation used by the family.
6. **Delivery:** versioned image, evidence, backup and upgrade/rollback
   procedure. Identify the public deployment before applying changes.

## Evidence already collected

Old image downloaded and inspected in Docker on Jatobá:
`linuxserver/babybuddy:2.8.0`, digest
`sha256:81ffeb763cbcb9f8b9807abca05e5c46170bd2777a88f441ec35b79b3e6dc813`.
Its Nginx forwards to `127.0.0.1:3000`; Gunicorn trusts 127.0.0.1/::1.
Initialization retains the key/database/media in /config. Published image 1.0.3
removed Nginx and receives traffic directly from the external proxy. The user
rejected this decision, which feature 011 corrected and validated in Docker on Jatobá.

The WSGI correction experiment does not represent the accepted architecture. Its
files were removed from the sources and archived outside the build, in
`babybuddy-for-android/artifacts/rejected-wsgi-proxy/`. That experiment was not published.
