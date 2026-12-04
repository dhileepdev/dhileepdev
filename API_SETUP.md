# Provider API setup

## What is configured

`config/sources.json` contains five supplied profiles and four pending providers. At present, only GitHub has an official public API suitable for scheduled collection. The other four are intentionally not wired to unofficial endpoints or private account data.

| Provider | Supported way to get values | Authentication/setup |
|---|---|---|
| GitHub | Official REST API: `GET /users/{username}` and `GET /users/{username}/repos` | No token for public profile/repository data. Paginate the repo endpoint. |
| Google Cloud Skills Boost | Public profile lists badges; individual public badge links or Open Badges JSON can be verified/imported | No public bulk personal-profile API identified. Make the profile and each badge public; supply badge links/export records. |
| HackerRank | Public profile and per-certificate verification links; manual import for public-profile badges/stats | HackerRank for Work APIs use enterprise tokens for test/candidate workflows, not personal Community profile stats. |
| LeetCode | Manual values and public profile link only | No documented public API. Its Terms prohibit crawling/scraping, so the undocumented GraphQL endpoint is not configured. |
| TryHackMe | Public profile and badge evidence; manual import for an individual profile | Official API is the Enterprise/Education API, authenticated by an organisation key and scoped to that organisation's learners. It is not a personal-profile API. |

## GitHub values

The adapter uses unauthenticated requests to:

```text
GET https://api.github.com/users/dhileepdev
GET https://api.github.com/users/dhileepdev/repos?per_page=100&sort=updated
```

These provide public repository count, follower count, and public repository stars. The adapter should follow pagination links before summing stars so repositories beyond the first 100 are included. The registry deliberately does not request private account data.

No token is needed for a weekly run. If a token is ever needed to increase API rate limits, create a fine-grained token with only public repository/profile read access and store it as a repository Actions secret. Never put it in `sources.json` or commit it.

## Google Cloud credentials

Google Skills help says public profiles include earned badges. Google Cloud credentials are being moved into a Credly-powered credential wallet, and each badge can be shared/verified. For supported automation without scraping the profile page, use the individual public badge assertion/verification URLs or exported Open Badges JSON. Add each one as a verified registry item with its credential URL and award date.

## Why the other profile endpoints remain manual

- HackerRank's documented API is designed for HackerRank for Work customers and enterprise recruiting workflows. Its available APIs do not provide a supported personal profile endpoint for the supplied Community handle.
- LeetCode's commonly used GraphQL interface is undocumented. Its Terms explicitly prohibit crawling and scraping, so the registry should not poll it.
- TryHackMe's documented API requires an organisation API key and returns data for that organisation's learners. It is not an individual account API. Do not create or use an organisation key for an unrelated personal account.

For these sources, provide public certificate/badge verification URLs or exported credential records. The registry will render those as badges without inventing scores. If you have a TryHackMe organisation tenant that includes this username, set `THM_API_KEY` as a GitHub Actions secret and add a separate organisation-scoped adapter rather than putting the key in config.

## Official references

- [GitHub REST API: users](https://docs.github.com/en/rest/users/users)
- [Google Skills: share your public profile](https://support.google.com/qwiklabs/answer/9222527)
- [Google Cloud Credential Wallet](https://support.google.com/cloud-certification/answer/13258004)
- [HackerRank API overview](https://support.hackerrank.com/articles/2067417637-api-overview)
- [LeetCode Terms of Service](https://leetcode.com/terms/)
- [TryHackMe Enterprise & Education API](https://help.tryhackme.com/en/articles/16974211-tryhackme-enterprise-education-api)
