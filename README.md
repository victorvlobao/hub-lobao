# Lobão Hub · Hub do Assessor

Ferramentas de apoio para assessoria de investimentos, num único `index.html`, no visual preto e amarelo.

**No ar:** https://victorvlobao.github.io/hub-lobao/

## Ferramentas
| Grupo | Ferramenta |
|---|---|
| Pipeline | Pipes (captação, alocação, seguros, consórcio) · Clientes · Agenda · Metas · Histórico · Minha base |
| Assessoria | Montar carteira · Simular troca · Comparações (isento × tributado) · Planejamento · Renda variável (estruturadas) |
| Patrimônio | Venda de RV (e-mail de "de acordo" e DARF) · Proteção e sucessão |
| Mercado | Gráficos de mercado · FIIs e ações · Radar de notícias |
| Materiais | Apresentação (boas-vindas, portabilidade, revisão, PJ) |

## Dados
- **Seus dados** (clientes, pipes, metas, carteiras) ficam só no `localStorage` do navegador. Nada vai para o GitHub. Use **Minha base → Salvar backup** para levar a outro aparelho.
- **Dados de mercado** são coletados pelo `coletar.py` no GitHub Actions (dias úteis a cada 30 min) e publicados em `data/`:
  - `mercado.json`: Yahoo Finance (índices, câmbio, commodities, ações) e Banco Central (Selic, CDI, IPCA 12m)
  - `ativos.json`: FIIs e ações listados em `tickers.txt` (preço, variação, proventos e DY 12m)
  - `noticias.json`: manchetes (só título e link) de InfoMoney, Money Times, Exame, g1, Seu Dinheiro, Bloomberg Línea, CNBC e outros

Para acompanhar outros FIIs ou ações, edite `tickers.txt`.

## Publicação
O workflow `Publicar Hub` roda a cada push e nos horários agendados. O GitHub pausa agendamentos de repositórios sem atividade por 60 dias; se isso acontecer, é só rodar o workflow manualmente na aba Actions.

---
Ferramenta de apoio ao trabalho do assessor. Simulações não constituem recomendação de investimento.
