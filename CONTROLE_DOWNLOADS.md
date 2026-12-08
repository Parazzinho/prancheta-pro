# Controle de Downloads, Usuários Ativos e Monetização Futura — Prancheta PRO

Você pode evoluir o controle de downloads em **3 níveis**, sem precisar reescrever o app:

---

## Nível 1 — Já Ativo Hoje (Custo R$ 0)
O GitHub Releases conta automaticamente cada download de cada arquivo.
- **Ver suas estatísticas em 1 segundo:** rode no PowerShell:
  ```powershell
  .\check_downloads.ps1
  ```
- Ele separa automaticamente **Instalações Novas (`PranchetaPRO-*.zip`)** de **Atualizações OTA (`dist-*.zip`)**, e a sua Landing Page (`https://parazzinho.github.io/prancheta-pro/`) exibe o contador total ao vivo!

---

## Nível 2 — Saber Quantos Usuários Usam o App Todo Dia (DAU / MAU — Custo R$ 0)
No futuro, se quiser saber quantas pessoas estão com o Prancheta PRO aberto por dia (e em qual versão):
1. Crie uma conta gratuita no **Cloudflare Workers** (100.000 requisições/dia grátis).
2. Coloque um Worker de 20 linhas que responde o `manifest.json` do GitHub e incrementa um contador anônimo por dia/versão no Cloudflare KV (sem coletar nenhum dado pessoal ou nome de usuário!).
3. Aponte `"manifest_url": "https://api.pranchetapro.workers.dev/manifest.json"` no `update_config.json`.
   - Toda vez que o app abrir e checar atualizações, você vê o número exato de usuários ativos por dia e versão!

---

## Nível 3 — Limitar Downloads (Beta Fechado) ou Versão Paga / PRO
Se no futuro você quiser **limitar o número de downloads** (ex.: liberar só para 500 membros do Discord) ou **monetizar**:
- **Para distribuição controlada ou paga (sem programar servidor):**
  - Use **Gumroad**, **Lemon Squeezy** ou **Kiwify** — lá você define limite exato de downloads/vagas, gera cupom ou cobra mensalidade/pagamento único, e entrega o link do ZIP + chave de licença.
- **Para bloquear updates OTA por chave de licença:**
  - Basta adicionar um campo `license_key` no `update_config.json` validado pelo mesmo Cloudflare Worker antes de devolver os links do `manifest.json`.
