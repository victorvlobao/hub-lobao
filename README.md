# Hub do Assessor

Ferramentas de apoio para assessoria de investimentos, no visual preto e amarelo, com acesso por senha.

**No ar:** https://victorvlobao.github.io/hub-lobao/

## Ferramentas
| Grupo | Ferramenta |
|---|---|
| Pipeline | Pipes (captação, alocação, seguros, consórcio) · Clientes · Agenda · Metas · Histórico · Minha base |
| Assessoria | Montar carteira · Simular troca · Comparações (isento × tributado) · Planejamento · Renda variável (estruturadas) |
| Patrimônio | Venda de RV (e-mail de "de acordo" e DARF) · Proteção e sucessão |
| Mercado | Gráficos de mercado · FIIs e ações · Radar de notícias |
| Materiais | Apresentação (boas-vindas, portabilidade, revisão, PJ) |

## Acesso (usuário e senha)
Cada usuário entra com o próprio usuário e senha. O app fica criptografado em `hub.enc`: uma chave de conteúdo (AES-256-GCM) embrulhada uma vez por usuário, com uma chave derivada da senha dele (PBKDF2-SHA256). As senhas não ficam em nenhum arquivo do repositório.

A mesma conta entra no Firebase (`usuario@hub-lobao.app`), e cada usuário sincroniza o próprio cofre na nuvem, criptografado com a senha dele.

Para editar o app ou trocar usuários/senhas:
```
HUB_USUARIOS='{"usuario":"senha"}' python tools/cofre.py abrir hub.enc app.html      # código aberto (não commitar)
HUB_USUARIOS='{"usuario":"senha", ...}' python tools/cofre.py fechar app.html hub.enc
```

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
