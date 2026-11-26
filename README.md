# Lobão Hub · Hub do Assessor

Ferramentas de apoio para assessoria de investimentos, num único `index.html`.

## O que tem
- **Montar carteira**: alocação nas 9 classes, valor total, alvo por classe e modo apresentação com PDF.
- **Simular troca**: posição atual × proposta, com IR regressivo, ponto de equilíbrio e gráfico.
- **Comparações**: isento × tributado (LCI/LCA × CDB), líquido de IR e taxa equivalente.

Os dados ficam no `localStorage` do navegador; nada é enviado para servidor.

## Publicar no GitHub Pages
1. Suba estes arquivos para um repositório (ex.: `hub-lobao`), na branch `main`.
2. Em **Settings → Pages → Build and deployment → Source**, escolha **GitHub Actions**.
3. O workflow `Publicar Hub` roda a cada push. O link fica em `https://SEU-USUARIO.github.io/hub-lobao/`.

---
Ferramenta de apoio. Simulações não constituem recomendação de investimento.
