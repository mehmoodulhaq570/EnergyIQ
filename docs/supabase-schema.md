[EnergyIQ](../README.md) › [Docs](README.md) › Database

# Supabase schema

The schema is `supabase/migrations/001_init.sql`. Apply it in the Supabase SQL editor, or:

```bash
DATABASE_URL=postgresql://... python backend/run_schema.py
python backend/seed_appliances.py   # needs SUPABASE_SERVICE_ROLE_KEY
```

| Table | What it holds |
| --- | --- |
| `appliances` | The appliance catalog (public read) |
| `energy_profiles` | The inputs of each saved analysis (`input` keeps the full JSON) |
| `energy_profile_appliances` | Appliance rows of a profile |
| `analyses` | Saved results: headline columns for lists plus `request` and `result` JSON, optional `share_token` |
| `chat_sessions`, `chat_messages` | Saved advisor conversations, linked to an analysis |

## Security

- Row-level security is on for every table. Users can only read and write rows whose
  `user_id` is theirs; child rows check the parent's owner.
- The backend uses the **anon key with the user's token** for every user request, so RLS
  applies. The service-role key is only for admin scripts.
- Shared links go through `get_shared_analysis(token)`, a `security definer` function
  that returns one analysis's title, request and result for a matching token (at least 16
  characters) and nothing else.

## Auth settings

In Supabase → Authentication: enable Email (magic link) and, if you want, Google. Add
`https://<your-domain>/auth/callback` (and `http://localhost:3000/auth/callback` for
development) to the redirect URLs.
