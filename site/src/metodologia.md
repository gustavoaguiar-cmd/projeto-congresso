---
title: Como funciona
---

# Como funciona

## O que é medido

Para cada votação nominal do plenário, o voto de cada parlamentar é comparado com a orientação do governo. O percentual de alinhamento é a parcela de votos iguais à orientação, entre os votos em que a comparação é possível.

Os resultados são **associações estatísticas**. Votar com o governo não indica, por si só, qualquer irregularidade: partidos da base votam com o governo por afinidade programática, e o contrário vale para a oposição.

## Como cada voto é classificado

| Rótulo | Quando | Entra no %? |
| --- | --- | --- |
| seguiu | voto igual à orientação (obstruir quando o governo orienta Não conta como seguir) | sim |
| contrariou | voto Sim ou Não contrário à orientação | sim |
| governo liberou | o governo liberou a bancada | não |
| governo não orientou | sem orientação registrada e sem voto do líder para inferir | não |
| absteve-se | abstenção | não |
| presidiu a sessão | presidia a sessão e não votou | não |
| voto secreto | Senado: votação secreta, sem o sentido do voto | não |
| ausente ou licenciado | Senado: códigos de ausência, licença ou missão | não |

## Orientação do governo

- **Câmara:** orientação registrada pela bancada do governo (grafada "GOV." até 2022 e "Governo" desde 2023). Sem ela, usa-se o voto do Líder do Governo na Câmara, marcado como inferido; o voto do próprio líder não conta nesses casos.
- **Senado:** orientação registrada pela liderança do governo.

## Cuidados

- Parlamentares com poucos votos comparáveis (menos de 50 na Câmara, 20 no Senado) não aparecem nas listas.
- O governismo é sempre calculado por legislatura ou por governo, nunca somando governos diferentes.
- Partido exibido: o mais recente do parlamentar no período.

## Fontes e licença

- [Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br)
- [Dados Abertos do Senado Federal](https://www12.senado.leg.br/dados-abertos)
- Dados derivados: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt_BR). Código: MIT.

Encontrou um erro? Escreva para contato@projetocongresso.com.br. Pedidos de correção seguem o mesmo canal para todos.

## Por que aparecem mais de 513 deputados (e mais de 81 senadores)

A Câmara tem 513 cadeiras e o Senado, 81. Ao longo de um mandato, porém, mais gente passa por elas: quando o titular se afasta para ser ministro ou secretário, tira licença, renuncia ou morre, o suplente assume e passa a votar. Por isso a lista de um período tem mais pessoas do que cadeiras. Nas páginas da Câmara e do Senado, o filtro "Em exercício hoje" mostra só quem ocupa as cadeiras agora.

## Emendas e votos

**De onde vêm os pagamentos.** Do arquivo de emendas parlamentares do Portal da Transparência (CGU), com o valor efetivamente recebido por mês por cada favorecido, de 2019 em diante.

**Como o pagamento chega ao parlamentar.** A fonte traz o nome do autor de cada emenda individual, não o número do cadastro. Ligamos o nome ao cadastro da Câmara e do Senado em etapas: nome idêntico; todas as palavras do nome contidas no nome do parlamentar; o mesmo sem sufixos como Filho e Júnior; e grafia quase igual. Títulos como "Dr." e "Pastor" são considerados nas duas formas. Se mais de uma pessoa servir, o autor fica de fora: preferimos perder um pedaço do dinheiro a atribuí-lo à pessoa errada. Casos conferidos à mão ficam em `seeds/autores_emendas.csv`, com o motivo. Quem foi deputado e depois senador tem o pagamento atribuído à Casa em que estava no mês.

**Onde o dinheiro foi aplicado.** Parte dos pagamentos vai para quem opera ou executa a emenda: a Caixa ou o Banco do Brasil, que operam convênios e contratos de repasse, órgãos federais, ou empresas que venderam um produto ou serviço (identificadas pela natureza jurídica). O endereço de quem recebeu não é onde o dinheiro foi aplicado. Sem convênio nem local na emenda, o pagamento aparece como "local não informado". Nesses casos usamos o local do convênio da emenda (dividindo o valor na proporção de cada convênio, quando há mais de um) ou, sem convênio, o local de aplicação indicado na própria emenda. A soma dos valores não muda; só o lugar.

**Por habitante.** O valor por estado é dividido pela população estimada pelo IBGE (tabela 6579 do SIDRA, último ano disponível).

**Páginas de município.** Cada município que recebeu emendas tem uma página com o total pago desde 2019 (todos os tipos de emenda), o valor por habitante, a posição no estado por habitante e a lista de quem mandou emendas individuais. O nome do município no Portal é ligado ao cadastro do IBGE pelo nome sem acentos e sem pontuação, dentro do mesmo estado; nomes antigos ou com grafia diferente ficam em `seeds/municipios_nomes.csv`. Pagamentos ao governo do estado ou a órgãos estaduais não entram na conta de nenhuma cidade, porque o endereço deles é a capital, mas o dinheiro pode ser aplicado em qualquer lugar do estado (no Distrito Federal, estado e cidade são o mesmo). Fundações, associações e outras entidades privadas também podem ter sede longe de onde executam o projeto: quando a emenda indica outro estado, o pagamento vai para esse estado; quando a emenda é nacional ou para vários lugares e o parlamentar é de outro estado, o pagamento fica sem local definido e não conta para a cidade da sede. Prefeituras e fundos municipais contam sempre onde estão (por exemplo, os municípios goianos vizinhos do Distrito Federal). O valor por habitante usa a população mais recente, para todo o período.

**O modelo.** Cada voto de deputado em que o governo orientou é uma linha: seguiu (1) ou não (0). O modelo compara cada deputado com ele mesmo (efeito fixo do deputado) e cada votação com ela mesma (efeito fixo da votação), e pergunta se, no mês seguinte a um pagamento, o voto com o governo fica mais frequente. Medimos o pagamento de duas formas: se houve algum (sim ou não) e quanto foi (por R$ 1 milhão). O erro-padrão é agrupado por deputado.

**O teste de controle.** O mesmo modelo inclui o pagamento do mês *seguinte* à votação. Se ele também aparece ligado ao voto, o padrão pode ter outra explicação: tendências próprias de cada deputado ou partido, ou o governo pagar depois das votações. Por isso o controle é um alerta, não uma prova em nenhum dos sentidos. Também mostramos um "estudo de evento", com os pagamentos de 3 meses antes a 3 meses depois de cada votação.

**Testes de robustez.** Para não depender de uma escolha só, a conta é refeita em seis versões: erro-padrão agrupado por deputado e por mês; cada deputado comparado com ele mesmo dentro de cada ano; deputados comparados só com colegas do mesmo partido na mesma votação; valores em escala logarítmica; sem o primeiro ano de cada legislatura (quando quem acabou de chegar quase não recebe, porque as emendas daquele ano foram apresentadas pela legislatura anterior); e com os meses de valor extremo limitados ao percentil 99. O site diz em quantas versões o resultado se mantém.

**Muitos números, uma frase.** São dois governos, duas medidas e três meses, e com tantos números algum pode parecer "claro" por acaso. A frase principal usa a medida em R$ milhões e o mês anterior. Para ser transparente: na primeira versão do site a frase usava a medida sim ou não, e passamos para a de R$ milhões depois de ver os primeiros resultados, por ela considerar o tamanho do pagamento. Por isso as duas medidas, o controle e as versões alternativas aparecem completas na página de emendas.

**Cota de cada Casa.** Dentro de cada Casa a cota individual é igual para todos. Desde 2023 (Emenda Constitucional 126/2022), 1,55% da receita corrente líquida vai para os 513 deputados e 0,45% para os 81 senadores, então a cota de um senador é maior.

**Limites.** É associação estatística, não prova de troca de voto nem de conduta individual. As emendas individuais são obrigatórias desde 2015; o governo tem influência sobre o ritmo dos pagamentos, mas o momento também depende de regras do orçamento, do tipo de emenda e de quem recebe. Emendas de bancada, comissão e relator entram nos totais por estado, mas não no cruzamento com votos, porque a fonte não diz qual parlamentar indicou cada valor.

## Fundo eleitoral e eleições

**De onde vêm os dados.** Do TSE (dados abertos): a lista de candidatos a deputado federal, os votos de cada um por município e a prestação de contas das campanhas, nas eleições de 2018, 2022 e 2026. O fundo eleitoral é o Fundo Especial de Financiamento de Campanha (FEFC): somamos todas as receitas de cada candidato que o TSE registra como vindas desse fundo, inclusive as repassadas por outros candidatos.

**Quem tentou a reeleição.** É quem exerceu o mandato na legislatura que terminava (titular ou suplente) e se candidatou de novo a deputado federal. A Câmara não publica o CPF no cadastro dos deputados, então a ligação com a candidatura é pelo nome civil no mesmo estado e, se não der, pelo nome de urna; se mais de uma pessoa servir, fica sem ligação. Quem foi para outro cargo (senador, governador) não entra.

**Emendas do mandato.** As emendas individuais pagas a cada deputado do começo da legislatura (fevereiro) até o mês anterior à eleição. Para 2018, os pagamentos do Portal começam praticamente em 2016 (em 2015 há só R$ 20 milhões ligados a parlamentares), então o primeiro ano do mandato fica de fora. Somar emendas e fundo eleitoral mostra os recursos com que cada um contou, mas são dinheiros diferentes: a emenda vai para o município ou a entidade, não para o deputado.

**Os modelos.** Para a chance de se eleger: um modelo de probabilidade linear em que cada candidato é uma linha (eleito ou não), com efeitos fixos de estado e de partido em cada eleição e erro-padrão agrupado por partido. Entre quem tentou a reeleição, as variáveis são as emendas pagas no mandato e o fundo eleitoral, em R$ milhões. Como suplentes ficam menos tempo no cargo, recebem menos emendas e se reelegem menos, refazemos a conta só com os titulares eleitos na eleição anterior.

**Onde estão os votos.** Para cada deputado que tentou a reeleição, olhamos todos os municípios do estado dele: quantos votos teve em cada um e quanto mandou em emendas para lá. O modelo compara municípios do mesmo deputado e o mesmo município entre deputados (efeitos fixos de deputado e de município). O Distrito Federal fica de fora dessa parte, porque é um município só.

**Limites.** Tudo é associação, não causa. Quem tem mais chance de ganhar também tende a receber mais fundo do partido; e o deputado manda emendas para onde já tem eleitores. Os números mostram padrões, não provam que dinheiro compra voto nem avaliam a conduta de ninguém.
