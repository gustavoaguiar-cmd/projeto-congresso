# Estudo de caso: Projeto Congresso

*Como transformar dados públicos dispersos em respostas verificáveis sobre o Congresso brasileiro.*

🇬🇧 [English version](case-study.md) · 🌐 [projetocongresso.com.br](https://projetocongresso.com.br)

## 1. O problema

Emendas parlamentares são a parte do Orçamento da União que cada deputado e senador indica para um município, um
estado ou uma entidade. Desde 2023 passam de R$ 20 bilhões por ano só nas emendas individuais. A pergunta pública é
recorrente: **o pagamento dessas emendas anda junto com o voto a favor do governo? E ajuda a reeleger quem as indica?**

Os dados para responder existem, mas estão em lugares diferentes, com formatos e identificadores diferentes:

| Fonte | O que traz | A dificuldade |
| --- | --- | --- |
| Câmara dos Deputados (API e CSV) | Cada voto nominal e a orientação de cada bancada | A orientação do governo nem sempre é registrada |
| Senado Federal (API) | Votações e votos | Códigos próprios de ausência, licença e voto secreto |
| Portal da Transparência (CGU) | Cada pagamento de emenda e quem recebeu | Traz o *nome* do autor, não o cadastro; quem recebe nem sempre é o destino |
| IBGE (SIDRA) | População por município | Colunas com nomes técnicos (D1C, NC...) fáceis de confundir |
| TSE | Candidatos, votos por município, prestação de contas | Arquivos de mais de 1 GB, codificação de texto diferente por ano |

## 2. Decisões de método

**Comparar cada parlamentar com ele mesmo.** Quem é da base do governo vota com o governo e também pode receber mais
emendas. Comparar parlamentares diferentes misturaria as duas coisas. O modelo usa efeitos fixos de deputado e de
votação e pergunta se, no mês seguinte a um pagamento, o mesmo deputado vota mais com o governo do que costuma votar.

**Um teste de controle contra conclusões apressadas.** O mesmo modelo inclui o pagamento do mês *seguinte* à votação.
Se ele também aparece ligado ao voto, o padrão pode ter outra explicação. O site mostra esse alerta junto com o
resultado, além de seis versões alternativas da conta (robustez).

**Preferir perder dado a errar a pessoa.** Na ligação entre nomes e parlamentares, se mais de uma pessoa servir, o
registro fica de fora. Mesmo assim, 99,9% do valor das emendas individuais fica ligado.

**Escolhas declaradas.** A frase principal do site passou da medida "recebeu ou não" para a medida em R$ milhões depois
dos primeiros resultados. A página de método diz isso abertamente, porque mudar a medida depois de ver o dado pode
inflar a chance de achar algo por acaso.

**Linguagem neutra.** Todo resultado é apresentado como associação estatística, nunca como acusação. A mesma régua vale
para todos os governos e partidos.

## 3. Erros que o próprio processo encontrou

Boa parte do valor do projeto está nas conferências automáticas que rodam todo dia e nos erros que elas revelaram.

**O deputado com emendas em Brasília.** Na página de um deputado do Espírito Santo, parte das emendas aparecia em
Brasília e em outros estados. A causa: pagamentos feitos à Caixa, a órgãos federais e a empresas fornecedoras eram
contados no endereço de quem recebeu. A correção marca esses casos como intermediários e usa o local do convênio ou o
indicado na própria emenda. Um teste automatizado impede que o erro volte.

**A coluna errada do IBGE.** O valor por habitante de cada estado estava errado: o programa lia a coluna do "nível
territorial" (igual para todos) em vez da coluna do código do lugar. Ninguém tinha notado. A correção veio com um teste
que falha se a coluna errada voltar a ser usada.

**Deputados do Amapá na página de Vitória.** A página do município de Vitória listava parlamentares de vários estados.
Fundações de apoio e associações recebem emendas de todo o país e executam projetos em outros lugares, mas o Portal
registra o endereço da sede. A regra nova trata essas entidades como intermediárias quando a emenda não define o local
e o parlamentar é de outro estado. O dinheiro de entidades privadas atribuído a cidades de outro estado caiu de cerca
de R$ 1 bilhão para R$ 13 milhões, e prefeituras e fundos municipais continuam contando onde estão.

**Grupos que mudavam a cada execução.** Na página de eleições, os candidatos sem fundo eleitoral empatavam e a divisão
em grupos variava de um dia para o outro. Um critério de desempate estável resolveu.

## 4. Engenharia

- **Coleta resiliente:** novas tentativas automáticas, cache dos anos fechados e cópia de segurança. Se uma fonte
  falha, a atualização usa a cópia anterior ou para antes de publicar: o site nunca mostra números pela metade.
- **DuckDB e Parquet:** os cruzamentos são consultas SQL sobre arquivos Parquet, sem servidor de banco de dados.
- **Testes:** cada regra sensível (quem conta como intermediário, como se liga um nome, como se lê o IBGE) tem um teste
  com dados de teste.
- **Automação:** o GitHub Actions coleta, cruza, roda os modelos, gera cerca de 8.800 páginas em três idiomas e publica
  no Cloudflare Pages todos os dias, sem custo.
- **Dados abertos de volta:** as tabelas tratadas vão para o Hugging Face (CC BY 4.0), para que qualquer pessoa confira
  ou reaproveite.

## 5. O que os dados mostram hoje

Os números se atualizam todo dia no site. Em linhas gerais:

- No governo atual, há uma associação positiva e pequena entre pagamento de emendas e voto com o governo, que se mantém
  nas versões alternativas; o teste de controle pede cautela. No governo anterior, não há associação clara.
- Entre quem tentou a reeleição para deputado federal, mais emendas pagas no mandato se associam a mais chance de se
  reeleger. O fundo eleitoral, nesse grupo, não mostra associação clara.
- Os votos de um deputado típico vêm, em boa parte, dos municípios para onde ele mandou emendas. A relação vale nos dois
  sentidos: o deputado também manda emendas para onde já tem eleitores.

## 6. O que este projeto demonstra

- Conhecimento do processo orçamentário e das emendas parlamentares, da execução financeira ao município.
- Desenho de método estatístico com controles, testes de robustez e transparência sobre as escolhas.
- Engenharia de dados de ponta a ponta: coleta de fontes públicas instáveis, cruzamento de bases sem chave comum,
  testes, automação e publicação.
- Comunicação de resultados técnicos em linguagem simples e em três idiomas.
