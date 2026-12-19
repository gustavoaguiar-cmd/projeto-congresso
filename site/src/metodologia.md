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

**Onde o dinheiro foi aplicado.** Parte dos pagamentos vai para a Caixa ou o Banco do Brasil, que operam convênios e contratos de repasse, ou para empresas pagas em Brasília. Nesses casos usamos o local do convênio da emenda (dividindo o valor na proporção de cada convênio, quando há mais de um) ou, sem convênio, o local de aplicação indicado na própria emenda. A soma dos valores não muda; só o lugar.

**Por habitante.** O valor por estado é dividido pela população estimada pelo IBGE (tabela 6579 do SIDRA, último ano disponível).

**O modelo.** Cada voto de deputado em que o governo orientou é uma linha: seguiu (1) ou não (0). O modelo compara cada deputado com ele mesmo (efeito fixo do deputado) e cada votação com ela mesma (efeito fixo da votação), e pergunta se, no mês seguinte a um pagamento, o voto com o governo fica mais frequente. Medimos o pagamento de duas formas: se houve algum (sim ou não) e quanto foi (por R$ 1 milhão). O erro-padrão é agrupado por deputado.

**O teste de controle.** O mesmo modelo inclui o pagamento do mês *seguinte* à votação. Como o futuro não muda o voto de hoje, esse número deveria ficar perto de zero. Se não ficar, o padrão provavelmente vem de outra coisa (por exemplo, épocas do ano em que o governo paga mais e também ganha mais votações), e o site diz isso.

**Limites.** É associação estatística, não prova de troca de voto nem de conduta individual. As emendas individuais são obrigatórias desde 2015; o que o governo controla é o ritmo dos pagamentos. Emendas de bancada, comissão e relator entram nos totais por estado, mas não no cruzamento com votos, porque a fonte não diz qual parlamentar indicou cada valor.
