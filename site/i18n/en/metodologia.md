---
title: How it works
---

# How it works

## What is measured

For every roll-call floor vote, each legislator's vote is compared with the government's voting guidance. The alignment percentage is the share of votes that matched the guidance, among the votes where a comparison is possible.

The results are **statistical associations**. Voting with the government does not, by itself, indicate any wrongdoing: coalition parties vote with the government because they share its agenda, and the reverse holds for the opposition.

## How each vote is classified

| Label | When | Counts in the %? |
| --- | --- | --- |
| followed | vote matches the guidance (obstructing when the government advises No counts as following) | yes |
| went against | Yes or No vote contrary to the guidance | yes |
| free vote | the government released its coalition | no |
| no guidance | no guidance recorded and no leader's vote to infer it from | no |
| abstained | abstention | no |
| presided | was presiding the session and did not vote | no |
| secret ballot | Senate: secret vote, direction not recorded | no |
| absent or on leave | Senate: codes for absence, leave or official mission | no |

## Government guidance

- **Chamber:** guidance recorded by the government's caucus (written "GOV." until 2022 and "Governo" since 2023). When missing, we use the vote of the Government Leader in the Chamber, marked as inferred; in those cases the leader's own vote does not count.
- **Senate:** guidance recorded by the government's leadership.

## Caveats

- Legislators with few comparable votes (fewer than 50 in the Chamber, 20 in the Senate) are not listed.
- Alignment is always calculated per legislature or per administration, never adding up different administrations.
- Party shown: the legislator's most recent party in the period.

## Why there are more than 513 deputies (and more than 81 senators)

The Chamber has 513 seats and the Senate 81. Over a term, however, more people hold them: when the incumbent steps away to become a minister or state secretary, takes leave, resigns or dies, the alternate takes over and starts voting. That is why a period's list has more people than seats. On the Chamber and Senate pages, the "In office today" filter shows only who holds the seats now.

## Amendments and votes

**Where the payments come from.** From the parliamentary amendments file of the Transparency Portal (CGU, the federal comptroller), with the amount actually received each month by each recipient, from 2019 on.

**How a payment is linked to a legislator.** The source gives the name of the author of each individual amendment, not a registry number. We match the name to the Chamber and Senate registries in steps: identical name; all words of the name contained in the legislator's name; the same without suffixes such as Filho and Júnior; and almost identical spelling. Titles such as "Dr." and "Pastor" are considered both ways. If more than one person fits, the author is left out: we would rather lose part of the money than assign it to the wrong person. Cases checked by hand are kept in `seeds/autores_emendas.csv`, with the reason. Someone who was a deputy and then a senator has each payment assigned to the house they were in that month.

**Where the money was spent.** Part of the payments go to whoever operates or carries out the amendment: Caixa or Banco do Brasil, which operate agreements and transfer contracts, federal agencies, or companies that sold a product or service (identified by their legal form). The recipient's address is not where the money was spent. Without an agreement or a place in the amendment, the payment shows as "place not stated". In those cases we use the location of the amendment's agreement (splitting the amount in proportion to each agreement when there is more than one) or, without an agreement, the location stated in the amendment itself. The total does not change; only the place.

**Per capita.** The value per state is divided by the population estimated by IBGE (SIDRA table 6579, latest year available).

**Municipality pages.** Each municipality that received amendments has a page with the total paid since 2019 (all amendment types), the amount per inhabitant, its rank in the state per inhabitant and the list of legislators who sent individual amendments. The municipality name in the Portal is linked to IBGE's registry by the name without accents or punctuation, within the same state; old names or different spellings are kept in `seeds/municipios_nomes.csv`. Payments to the state government or state agencies are not counted for any city, because their address is the state capital but the money may be spent anywhere in the state (in the Federal District, state and city are the same). Foundations, associations and other private organizations may also be based far from where they carry out the project: when the amendment names another state, the payment goes to that state; when the amendment is national or for several places and the legislator is from another state, the payment has no defined place and is not counted for the city where the organization is based. City governments and municipal funds are always counted where they are (for example, the Goiás municipalities next to the Federal District). The amount per inhabitant uses the latest population for the whole period. These pages are in Portuguese.

**The model.** Each deputy vote on which the government gave guidance is one row: followed (1) or not (0). The model compares each deputy with themselves (deputy fixed effect) and each vote with itself (vote fixed effect), and asks whether, in the month after a payment, votes with the government become more frequent. We measure the payment in two ways: whether there was any (yes or no) and how much (per R$ 1 million). Standard errors are clustered by deputy.

**The control test.** The same model includes the payment of the month *after* the vote. If that is also linked to the vote, the pattern may have another explanation: trends specific to each deputy or party, or the government paying after the votes. So the control is a warning sign, not proof either way. We also show an "event study", with payments from 3 months before to 3 months after each vote.

**Robustness tests.** So as not to depend on a single choice, the calculation is redone in six versions: errors clustered by deputy and by month; each deputy compared with themselves within each year; deputies compared only with same-party colleagues in the same vote; values on a logarithmic scale; without the first year of each legislature (when newcomers receive almost nothing, because that year's amendments were filed by the previous legislature); and with extreme months capped at the 99th percentile. The site says in how many versions the result holds.

**Many numbers, one sentence.** There are two administrations, two measures and three months, and with so many numbers some may look "clear" by chance. The main sentence uses the R$ million measure and the previous month. In the interest of transparency: in the first version of the site the sentence used the yes-or-no measure, and we switched to the R$ million one after seeing the first results, because it takes the size of the payment into account. That is why both measures, the control and the alternative versions are shown in full on the amendments page.

**Quota of each house.** Within each house the individual quota is the same for everyone. Since 2023 (Constitutional Amendment 126/2022), 1.55% of net current revenue goes to the 513 deputies and 0.45% to the 81 senators, so a senator's quota is larger.

**Limits.** This is a statistical association, not proof of vote trading or of individual conduct. Individual amendments have been mandatory since 2015; the government has influence over the pace of payments, but timing also depends on budget rules, the type of amendment and the recipient. State caucus, committee and rapporteur amendments are included in the state totals, but not in the comparison with votes, because the source does not say which legislator directed each amount.

## Campaign fund and elections

**Data sources.** From the Superior Electoral Court (TSE) open data: the list of federal deputy candidates, each candidate's votes by municipality and the campaign finance reports, for the 2018, 2022 and 2026 elections. The campaign fund is the Special Campaign Financing Fund (FEFC): we add up all of each candidate's revenue that the TSE records as coming from this fund, including transfers from other candidates.

**Who ran for re-election.** Anyone who held the seat in the legislature that was ending (full member or alternate) and ran again for federal deputy. The Chamber does not publish CPF numbers in the deputies' registry, so the link to the candidacy is by civil name within the same state and, failing that, by ballot name; if more than one person matches, no link is made. Those who ran for another office (senator, governor) are not included.

**Amendments during the term.** The individual amendments paid for each deputy from the start of the legislature (February) to the month before the election. For 2018, the Portal's payments start practically in 2016 (2015 has only R$ 20 million linked to legislators), so the first year of the term is left out. Adding amendments and campaign fund shows the resources each one could count on, but they are different kinds of money: an amendment goes to the municipality or organization, not to the deputy.

**The models.** For the chance of being elected: a linear probability model in which each candidate is a row (elected or not), with state and party fixed effects for each election and standard errors clustered by party. Among those who ran for re-election, the variables are the amendments paid during the term and the campaign fund, in R$ millions. Because alternates stay in office for less time, receive fewer amendments and are re-elected less often, we redo the calculation with only the full members elected in the previous election.

**Where the votes are.** For each deputy who ran for re-election, we look at every municipality in their state: how many votes they got in each and how much they sent there in amendments. The model compares municipalities of the same deputy and the same municipality across deputies (deputy and municipality fixed effects). The Federal District is left out of this part, because it is a single municipality.

**Limits.** All of this is association, not cause. Those with better chances of winning also tend to get more money from their party; and deputies send amendments to where they already have voters. The numbers show patterns; they do not prove that money buys votes or assess anyone's conduct.

## Sources and license

- [Chamber of Deputies open data](https://dadosabertos.camara.leg.br)
- [Federal Senate open data](https://www12.senado.leg.br/dados-abertos)
- [Transparency Portal (CGU)](https://portaldatransparencia.gov.br) and [IBGE](https://sidra.ibge.gov.br)
- Derived data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code: MIT.

Bill summaries, subjects and names come from the official sources in Portuguese.

Found a mistake? Write to contato@projetocongresso.com.br. Correction requests follow the same channel for everyone.
