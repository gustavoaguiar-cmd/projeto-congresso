# Case study: Projeto Congresso

*Turning scattered public data into verifiable answers about Brazil's National Congress.*

🇧🇷 [Versão em português](estudo-de-caso.md) · 🌐 [projetocongresso.com.br/en](https://projetocongresso.com.br/en/)

## 1. The problem

Budget amendments ("emendas parlamentares") are the part of Brazil's federal budget that each deputy and senator
directs to a municipality, a state or an organization. Since 2023, individual amendments alone have exceeded
R$ 20 billion a year. The public question keeps coming back: **do amendment payments go hand in hand with votes for the
government? And do they help the legislators who direct them get re-elected?**

The data to answer it exists, but it is spread across sources with different formats and identifiers:

| Source | What it provides | The difficulty |
| --- | --- | --- |
| Chamber of Deputies (API and CSV) | Every roll-call vote and each party's voting guidance | The government's guidance is not always recorded |
| Federal Senate (API) | Votes and voting sessions | Its own codes for absence, leave and secret ballots |
| Transparency Portal (CGU) | Every amendment payment and its payee | It gives the author's *name*, not an ID; the payee is not always the destination |
| IBGE (Brazilian statistics office) | Population by municipality | Technical column names (D1C, NC...) that are easy to mix up |
| TSE (electoral court) | Candidates, votes by municipality, campaign finance | Files over 1 GB, text encoding that changes from year to year |

## 2. Methodological choices

**Compare each legislator with themselves.** Members of the government's coalition vote with the government and may
also receive more amendments. Comparing different legislators would mix the two. The model uses deputy and roll-call
fixed effects and asks whether, in the month after a payment, the same deputy votes with the government more often than
usual.

**A placebo test against hasty conclusions.** The same model includes the payment made in the month *after* the vote.
If that also appears linked to the vote, the pattern may have another explanation. The site shows this warning next to
the result, along with six alternative specifications (robustness checks).

**Better to lose data than to blame the wrong person.** When matching names to legislators, a record is dropped if more
than one person fits. Even so, 99.9% of the value of individual amendments is matched.

**Choices made public.** The site's headline moved from the "paid or not" measure to the amount in R$ millions after the
first results were seen. The methodology page says so openly, because changing the measure after seeing the data can
raise the chance of a false positive.

**Neutral language.** Every finding is presented as a statistical association, never as an accusation, and the same
standard applies to every administration and party.

## 3. Errors the process itself caught

Much of the project's value lies in the automatic checks that run every day and in the errors they revealed.

**A deputy with amendments in Brasília.** On the page of a deputy from Espírito Santo, part of the amendments appeared
in Brasília and in other states. Payments to the federal savings bank, federal agencies and suppliers were being counted
at the payee's address. The fix marks these as intermediaries and uses the location of the agreement or the one stated in
the amendment. An automated test keeps the error from coming back.

**The wrong IBGE column.** The per-capita amount for each state was wrong: the code read the "territorial level" column
(the same for every row) instead of the place code. Nobody had noticed. The fix came with a test that fails if the wrong
column is ever used again.

**Deputies from Amapá on Vitória's page.** The page for the city of Vitória listed legislators from many states. Support
foundations and associations receive amendments from all over the country and run projects elsewhere, but the Portal
records their headquarters. The new rule treats them as intermediaries when the amendment does not define a location and
the legislator is from another state. The money from private organizations attributed to cities in another state fell
from about R$ 1 billion to R$ 13 million, while city governments and municipal funds still count where they are.

**Groups that changed on every run.** On the elections page, candidates with no campaign fund were tied, and the split
into groups changed from one day to the next. A stable tie-breaker fixed it.

## 4. Engineering

- **Resilient collection:** automatic retries, cached closed years and backup copies. If a source fails, the update
  uses the previous copy or stops before publishing: the site never shows partial numbers.
- **DuckDB and Parquet:** all joins are SQL queries over Parquet files, with no database server.
- **Tests:** every sensitive rule (who counts as an intermediary, how a name is matched, how IBGE data is read) has a test
  with test data.
- **Automation:** GitHub Actions collects, joins, runs the models, builds about 8,800 pages in three languages and
  publishes to Cloudflare Pages every day, at no cost.
- **Open data back to the public:** the processed tables go to Hugging Face (CC BY 4.0), so anyone can check or reuse them.

## 5. What the data shows today

The figures update daily on the site. Broadly:

- Under the current administration, there is a small positive association between amendment payments and votes with the
  government, which holds across the alternative specifications; the placebo test calls for caution. Under the previous
  administration, there is no clear association.
- Among deputies running for re-election, more amendments paid during the term are associated with a higher chance of
  being re-elected. The public campaign fund shows no clear association in this group.
- A typical deputy's votes come largely from the municipalities where they sent amendments. The link runs both ways:
  deputies also send amendments to where they already have voters.

## 6. What this project demonstrates

- Knowledge of the budget process and of parliamentary amendments, from appropriation to the municipality.
- Statistical design with controls, robustness checks and transparency about choices.
- End-to-end data engineering: collecting unstable public sources, joining datasets with no common key, testing,
  automation and publishing.
- Communicating technical results in plain language, in three languages.
