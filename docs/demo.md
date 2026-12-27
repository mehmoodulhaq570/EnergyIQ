[EnergyIQ](../README.md) › [Docs](README.md) › Demo script

# Demo script (about 5 minutes)

Start the stack (`docker compose -f docker/docker-compose.yml up --build`, or the two dev
servers from the README) and open http://localhost:3000.

1. **Landing page.** "Server online" shows the backend is up. Point out the promise:
   the engines calculate, the AI explains.
2. **Try a demo home** → the form opens with the Lahore house (2 ACs, 9 appliances).
   Step through Location → Property → Usage (show the appliance list, hours, watts) → Solar
   (goal, net billing, battery, loan). Press **Run analysis**.
3. **Dashboard.**
   - KPIs: average month, average bill, recommended size, monthly savings, payback, CO₂.
   - *Recommended system* and **Why this size**: the reasons come from the engine.
   - *Solar output vs your use*: summer peaks, exports in spring, the P10–P90 band.
   - *Your bill, line by line*: slab, rate, every charge; "assumed" tags are honest about
     charges that need checking.
   - *Compare system sizes* and *25-year cash flow*; press **Show as table** to show the
     accessible table view.
   - **Export PDF** opens the print dialog with a clean print layout.
4. **Ask the advisor.** Click "What if I add a 10 kWh battery?" — the answer re-runs the
   engine and quotes real numbers. Type "What if I install 3 kW instead?". If an AI key is
   set, mention the check: any number the AI can't back up gets the answer replaced.
5. **Urdu.** Press اردو in the header: the whole app switches to Urdu, right to left,
   numbers stay readable. Switch dark mode with the moon icon.
6. **Other inputs.** New analysis → load "Quetta house, past bills" (6 months of units fit
   to a seasonal curve, battery for load-shedding) or "Multan home, protected (150 units)"
   to show the protected tariff.
7. **Accounts (if Supabase is set up).** Sign in with a magic link, run an analysis, open
   **History**, press **Copy share link** and open it in a private window: a read-only copy.
