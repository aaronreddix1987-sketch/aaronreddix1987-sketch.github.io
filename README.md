# Total Transformation Inc.

Live site: https://aaronreddix1987-sketch.github.io/

| Page | URL |
|---|---|
| Home | https://aaronreddix1987-sketch.github.io/ |
| AI Front Office (pilot review) | https://aaronreddix1987-sketch.github.io/front-office.html |
| Case study | https://aaronreddix1987-sketch.github.io/case-study.html |
| Study guides | https://aaronreddix1987-sketch.github.io/ebooks.html |
| Link-in-bio page | https://aaronreddix1987-sketch.github.io/links.html |
| Contact | https://aaronreddix1987-sketch.github.io/contact.html |
| New books and reading editions | https://aaronreddix1987-sketch.github.io/new-books.html |
| Urban Digital Enterprise preview | https://aaronreddix1987-sketch.github.io/urban-digital-enterprise.html |
| Northline browser game | https://aaronreddix1987-sketch.github.io/games/northline/ |

The 74 paid digital products are listed on `download-shop.html` at existing one-time prices of $9 to $49; `ebooks.html` groups guides, workbooks and free resources. Each paid listing shows its file format, measured PDF page count, price and matched Stripe checkout link. Buyers follow the download instructions after payment. The $9 tracker checkout redirects to its delivery folder. Production file-delivery email has not been verified; do not promise an emailed attachment or a delivery deadline. Service offers keep their existing review-first routes; `front-office.html` explains the $97 pilot.
`new-books.html` presents twelve completed reading editions and the completed Urban Digital Enterprise field manual. These entries offer review-copy requests without a new price or checkout link. The only newly public book file is a clearly labeled seven-page flagship preview. Full reading editions and the full flagship are not included in the repository. `games/northline/` contains the four verified standalone runtime files for the original free browser game; its saves stay in the current browser. Shared styles live in `assets/site.css`.

## Publish and verify the funnel

Push an approved commit to `main` as usual. The existing GitHub Pages build publishes it. The read-only **TTI funnel release proof** workflow waits for the Pages run for that exact commit, checks that the live funnel files match it, and returns the Start Here and app URLs plus separate digital-product and service-lead destinations in its run summary. It never submits a review, opens a payment session, changes site data, or uses an ad account.

For the current committed checkout, run `python3 .github/scripts/verify_funnel_release.py --local-only` to check the routes before pushing, or omit `--local-only` to verify the existing Pages deployment. The latter uses public reads only; it does not deploy by itself. The workflow can also be run manually on `main` without republishing.
