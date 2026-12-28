# Temporary Render and Vercel demo

Use a single tester and invented examples. The login page is public. Registration is closed and the workspace requires a password. Render's free filesystem can lose all history. The demo serves publication notes without Ollama.

1. Import the GitHub repository as a Render Blueprint using the root `render.yaml`. Set `CORS_ORIGINS` to the exact production Vercel HTTPS origin without a trailing slash. If the domain has not been assigned, use `https://pending.invalid` until step 3.
2. Import the same branch at the repository root on Vercel. Use the Other framework preset. Set `RENDER_API_ORIGIN` to the generated HTTPS Render origin without a trailing slash. Leave the build and output settings to the repository. Never put the password on Vercel.
3. Update Render's `CORS_ORIGINS` to the assigned Vercel production URL. Wait for the deployment to finish. Check `/api/health/ready` and `/api/auth/registration` on Vercel. Expect a ready API and closed registration.
4. Sign in as `pilot` using the generated `DEMO_PASSWORD` in Render's environment settings. Check a citation, refresh the chat and sign out. Never share the same workspace between independent testers.
