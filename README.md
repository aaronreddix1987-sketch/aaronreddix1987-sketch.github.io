# Total Transformation Inc.

Live site: https://aaronreddix1987-sketch.github.io/

| Page | URL |
|---|---|
| Home | https://aaronreddix1987-sketch.github.io/ |
| AI Front Office (main offer, $97 7-day pilot) | https://aaronreddix1987-sketch.github.io/front-office.html |
| Case study | https://aaronreddix1987-sketch.github.io/case-study.html |
| Study guides | https://aaronreddix1987-sketch.github.io/ebooks.html |
| Link-in-bio page | https://aaronreddix1987-sketch.github.io/links.html |
| Contact | https://aaronreddix1987-sketch.github.io/contact.html |

Study guides: `ebooks.html` sells 43 guides, $27 to $47, through Stripe. Each one is emailed after checkout. The $97 pilot checkout is on `front-office.html`.
All other old pages forward to one of the pages above. Shared styles live in `assets/site.css`.

## Publish and verify the funnel

Push an approved commit to `main` as usual. The existing GitHub Pages build publishes it. The read-only **TTI funnel release proof** workflow waits for the Pages run for that exact commit, checks that the live funnel files match it, and returns the Start Here and app URLs plus separate digital-product and service-lead destinations in its run summary. It never submits a review, opens a payment session, changes site data, or uses an ad account.

For the current committed checkout, run `python3 .github/scripts/verify_funnel_release.py --local-only` to check the routes before pushing, or omit `--local-only` to verify the existing Pages deployment. The latter uses public reads only; it does not deploy by itself. The workflow can also be run manually on `main` without republishing.
