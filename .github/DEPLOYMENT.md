# Updating nciresearch.org

The site is plain HTML published by GitHub Pages from the `main` branch. Files in
this `.github` folder are not published.

## How the pages fit together

- **`nci-public.css`** styles every page. **`nci-site.js`** runs the mobile menu,
  share/cite buttons on briefs, the email signup forms, online giving and
  self-expiring deadlines.
- Every live page uses the same header (with the **Menu** button), footer and
  `<script defer src="/nci-site.js">`. Copy an existing page when you make a new one.
- Old addresses are kept as small redirect pages (for example `weekly-news.html`
  and `brief-1.html`), so links shared in the past keep working.

## The one rule

**Never upload an older copy of `nci-public.css` or `nci-site.js`.** On
September 30, 2026 an upload replaced the stylesheet with an older version,
which removed the mobile menu, the fonts and the footer styling on the live
site. Edit these two files in place (open the file on GitHub and use the
pencil icon) instead of uploading them from a ZIP.

## Light and dark mode

The site follows each visitor's device setting. The dark colors at the end of
`nci-public.css` and `nci-home.css` are generated from the normal rules above
them. After changing a color, run `python3 .github/scripts/make_dark_css.py`
and commit the result. Never edit the generated part by hand: put adjustments in
`EXTRA` inside that script. **Site check** fails if the two do not match.

## After every upload

GitHub runs **Site check** on each commit. Look for the green check or red X
next to the commit on the repository's main page.

- **Green check:** done.
- **Red X:** open it (Details → the failed step). Each line names the file and
  the problem, for example `nci-public.css: missing ".nav-toggle"` or
  `briefs.html: broken a link: /old-file.pdf`. Fix it or restore the previous
  version of that file from its History page.

To run the same check on your own computer, from the repository folder:

```
python3 .github/scripts/check_site.py
```

## Outside links

Every Monday, **Outside link check** follows each link that leaves the site
(official records, dockets, news stories). A red X means a link now returns
"not found": open the run, then **Summary**, to see the link and the page it is
on, and replace it with the record's new address or an archived copy. Sites that
refuse automated checks are listed separately and never cause a red X. To run it
by hand: **Actions → Outside link check → Run workflow**.

## Source standard

Every factual item links the record it comes from.

1. **Official primary records first:** legislative text and votes (congress.gov,
   govinfo.gov, senate.gov, clerk.house.gov, legislature.mi.gov), agency releases
   (michigan.gov, federal agencies), court records, public datasets and
   peer-reviewed research (DOI, PubMed).
2. **Established news organizations** only when they add detail no primary
   record has, and labeled as reporting (for example "Local 4 reporting").
3. **Advocacy or company statements** only to show that organization's own
   position or practice, and labeled as such ("AFL-CIO opposition statement").
4. **Never** party caucus or campaign sites. The site check rejects them.

Keep **Fact** and **NCI analysis** separate, and never endorse or oppose a
candidate, party, bill or ballot measure. Every brief footer carries the line
"NCI does not endorse or oppose legislation, ballot measures or candidates";
the site check enforces it.

## Focus areas and names (2027)

Use these three names, in this order, wherever the site describes NCI's work:

1. **Surveillance and identification** (lead project; includes facial recognition)
2. **Youth sports betting** (includes fan abuse driven by betting)
3. **Algorithms and personal data**

`initiatives.html` is the source for what each one covers, its status and its
limits. Change that page first, then the homepage, `about.html`, `contact.html`,
`briefings.html` and the shared footer. Data centers, the Atlas and Policy Watch
are supporting work. Community Equity Lab, BuildReady, GrowReady and Film Room are
archived: keep the pages and their **Archived** note, and do not invite new
partners there. Published briefs keep the older category line above the title
until their next edition, because edition checks protect that text.

Not all bad fan behavior is a betting issue. Tie it to betting only when a
source does.

## Common edits

**Policy Watch item.** In `policy-watch.html`, copy an existing
`<article class="brief-card">` card, keep the **Fact** / **NCI analysis**
labels and link the official source. Update the **Edition** and **Updated**
dates at the top of the page, and the three teaser cards in the
"Policy Watch" section of `index.html`.

**Deadlines that expire on their own.** Add the date the item closes to the list
item, and the site labels it "Closed" after that day:

```html
<li data-expires="2026-10-30"><strong>Oct. 30:</strong> Applications close. ...</li>
```

For an event rather than a deadline, add `data-expired-label="Past"`. To replace a
sentence after a date instead, add `data-expired-text="Text to show afterwards."`.

**New brief.** Copy an existing brief page, then add a card to `briefs.html`,
a line to `sitemap.xml`, and (if it is current) a card to the "Latest research"
section of `index.html`.

**Institutional identity.** The organization LinkedIn page is https://www.linkedin.com/company/northstar-civic-institute/ and Donavan Norman's verified researcher identifier is https://orcid.org/0009-0008-5704-6006. Keep the organization and Person identifiers distinct. Update the homepage and Research Directory structured identity records together. Do not add unissued ROR, ISNI, DOI or Candid identifiers. Research archive editions must preserve credited authors, original publication and research revision dates. Only set citation_pdf_url to a matching verified PDF. Preserve all historical downloads. The scholarly register is the source of record for formal report numbers; draft pilot identifiers are not public report numbers.

**Social links.** NCI's X account (`https://x.com/CivicNorthstar`) and Donavan
Norman's LinkedIn (`https://www.linkedin.com/in/donavannorman`) appear in the footer of
every page (`.footer-bottom`: "Founder on LinkedIn" and "NCI on X") and in the
"Direct email" panel of `contact.html`. The LinkedIn link is also in the Leadership
panel on `about.html`, and the X link is in the note under the email sign-up forms on
`index.html` and `policy-watch.html`. In the JSON-LD of `index.html`, `about.html` and the current briefs, the
NCI `Organization` lists the X account under `sameAs` and the founder/author `Person`
lists LinkedIn. Every page's `<head>` also carries
`<meta content="@CivicNorthstar" name="twitter:site"/>` so links shared on X credit the
account; copy it when you make a new page. Brief pages also get **Share on X** (credits
@CivicNorthstar) and **Share on LinkedIn** buttons from the brief tools in `nci-site.js`.
To change an address, update all of these places.

**Menu.** The Atlas appears in the menu by its full name, "Civic Governance Atlas". On
narrow desktops and tablets (761-940px) the brand name wraps to make room; check the
header at about 768px after changing menu items.

**Retire a page.** Replace its contents with a redirect page; copy
`weekly-news.html` and change the three addresses in it. Remove the page from
`sitemap.xml`.

## Daily updates

A scheduled research routine runs every morning at 6:47 a.m. Michigan time. It
looks for new Michigan, federal and (where relevant) international developments
in NCI's three research lanes. Each fact goes through three checks:

1. verified against an official or authoritative source,
2. re-verified independently in a second pass, and
3. the site check plus a line-by-line review of the changes.

The routine then pushes a branch named `daily-update-YYYY-MM-DD`. The
**Daily update** workflow opens a pull request for it and you get a notification.

- **Publication requires a separate decision.** Comments and approving reviews
  do not merge a daily update. Follow [the edition and release procedure](edition-integrity.md).
  Verify protection, the exact candidate and current main, successful required
  checks and applicable browser evidence. Obtain explicit owner approval for
  both the merge and the resulting Pages deployment. Verify them separately.
- **To reject:** close the pull request.
- If the pull request does not open automatically, turn on **Settings → Actions →
  General → Allow GitHub Actions to create and approve pull requests**, or open it
  from the branch yourself.

## Turning on the newsletter and online giving

Both are switched off until the accounts exist. At the top of `nci-site.js`:

```js
window.NCI_LINKS = window.NCI_LINKS || {
  newsletterAction: '',   // form "action" URL from your email service, e.g. Buttondown
  newsletterField: 'email',
  givingUrl: ''           // your online donation page, e.g. Zeffy or Givebutter
};
```

- With `newsletterAction` empty, the signup forms open the visitor's email app
  with a pre-written subscribe request to info@nciresearch.org.
- With `givingUrl` empty, the **Give online** button on the Support page stays
  hidden and visitors are offered **Arrange a gift by email**.

Paste the two links, commit, and both features switch on everywhere.


## Analytics and release checks

All NCI content pages load only the deferred first-party `/nci-tracking.js` controller. Never insert an inline Google tag. Redirects, the 404 page and the LSG disclosure page are excluded. Research pages, including all archives, have `data-nci-research` on the body. The controller loads GA4 only after affirmative consent; it offers a persistent settings control. After Allow, and only then, it grants ad measurement consent (`ad_storage`, `ad_user_data`) and keeps Google's ad click ID (`gclid`, `gbraid` or `wbraid`) on the landing page view, so visits from NCI's search ads can be counted. Ad personalization stays denied, and every other part of the address is still dropped. Owner approved December 22, 2026.

Run both checks before requesting release:

```
python3 .github/scripts/check_site.py
node --test .github/scripts/test_analytics.cjs
```

Events: page_view, brief_engaged (75% of main or 60 cumulative visible seconds), email_click, phone_click (NCI number only; the number is not sent), briefing_request_click, briefing_info_click, newsletter_intent_click, donation_intent_click and research_document_click (curated key-document access clicks). None of these is proof of a completed conversion. Keep confirmed inquiries, subscriptions, gifts and institutional use in separate organizational records. Never treat LSG referrals as NCI leads.

Before publishing and again after deployment, inspect the candidate in a real browser (no requests to Google before opt-in; one page_view after opt-in; no collection after withdrawal and reload; no personal form data in analytics requests, and no URL query other than a Google ad click ID on the landing page view). Test keyboard and mobile settings controls, expiry during an open tab, return from a suspended tab and cross-tab withdrawal. Use a browser fixture with Google requests intercepted for automated checks so synthetic traffic does not enter the production property. Record separate live Tag Assistant/network evidence for actual tag delivery, cookie removal and sanitized payloads. The Node tests use a simulated DOM and do not certify Google delivery or accessibility. In GA4, verify property ownership, retention, enhanced measurement (especially outbound links and forms), URL/email redaction, Google Signals and Ads links. Disable automatic outbound/form capture if it could transmit sensitive URLs. Inspect the current key-event and Ads conversion-action inventory, rather than assuming that legacy generate_lead is present. Treat page_view, first_visit, scroll, brief_engaged and email_click as reporting-only signals, not confirmed outcomes. Check both standard and custom campaign goals because secondary actions in custom goals can still be used for bidding. Before reclassifying an existing primary action, verify whether the account is an Ad Grants account and validate a meaningful completed action, rather than leaving the account without a legitimate conversion. Keep current settings unchanged pending owner approval. These are administrative tasks, not accomplished by source changes. Consent reduces attributable traffic; do not compare pre/post counts as if the measurement rules were unchanged. Record December 9, 2026 as the measurement cutover. Begin the first 28-day baseline only after browser and account verification passes. Report consented research page views, brief_engaged divided by research page views, intent clicks and separately verified organizational outcomes; distinguish missing data from zero. Use matching research page filters and exclude synthetic test traffic. Never treat intent or ordinary engagement as a confirmed outcome or change Ads bidding or property settings without explicit approval. 

### Measurement correction and baseline acceptance

- GA4: remove routine readership and intent from key-event reporting after approval; retain ordinary event reporting. Inspect the event rule behind `ads_conversion_Contact_Us_1` and any imported contact action; confirm against a successful submission or an actual NCI inquiry, not a contact-page visit or mailto click. Verify the data stream matches G-TNP9QNW082, enhanced measurement, redaction, retention, Google Signals, advertising settings and internal traffic handling in the administrative console.
- Google Ads: verify account-default and campaign-specific goals, including custom goals. Preserve historic reports and existing campaign status, budgets and bid strategies during correction. Do not count ordinary engagement or email clicks as completed leads. Validate meaningful grant-compliant conversions before removing or replacing the last active legitimate primary goal, if applicable. See [Google Ad Grants conversion policy](https://support.google.com/nonprofits/answer/9841491) and [Google Ads primary/secondary actions](https://support.google.com/google-ads/answer/11461796).
- NCI outcome register: record aggregate counts of confirmed research inquiries, scheduled briefings, verified subscriptions, received donations and documented institutional use from NCI-controlled records. Do not export names, email addresses, message content, or LSG activity to the analytics property. De-duplicate by internal record reference; only publish aggregates. A mailto click, signup intent, or donation link click is not a completed outcome.
- Acceptance: zero Google requests before opt-in in an actual browser; exactly one intended page_view per consented load; no custom collection after withdrawal/expiry; no personal data or full query strings in actual analytics payloads; verified account settings and a documented, meaningful conversion test. Only then start the 28-day baseline; report consented reach, qualified reading and separate confirmed outcomes. Mark preliminary GA4 totals as such and avoid pre/post comparisons across tracking regimes.

#### Grant-aligned key-document access candidate (draft; not configured in Google)

Google's [Ad Grants conversion setup guide](https://support.google.com/nonprofits/answer/9841491), reviewed 2026-12-09, recognizes key-document downloads as a possible meaningful action and permits a relevant action-button click when no confirmation page exists. The consented `research_document_click` event records access intent for the seven current registered studies on /briefs.html or each study's own page. It counts once per study per page load across PDF and Word. A library event cannot identify a study. The payload omits the file name and destination. A click does not prove receipt, reading or an inquiry. Keep the seven edition paths and both analytics test suites synchronized with the publication register. Historical and institutional files remain excluded. Earlier five-study library-only results have different coverage. Test link reachability, consent, payload, keyboard activation, and live event receipt before proposing this as a grant conversion, with Count=One per ad click and truthful naming. Do not import or designate it as primary until separately approved. Review the contact-page event rule: the current contact page uses mailto links, with no submission confirmation. Do not treat a visit or mailto click as a confirmed inquiry. Confirm grant account identity, valid meaningful conversion and campaign goal configuration before changing existing primary actions; Ad Grants compliance also depends on bidding, CTR and other account requirements outside this PR. See [Google account management policy](https://support.google.com/nonprofits/answer/117827).
