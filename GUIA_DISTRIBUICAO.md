# Guia de Distribuição & Automação 100% — Prancheta PRO

O **Prancheta PRO** já está pronto para distribuição pública (Windows 64-bit, 100% offline, instalador automático de plugin para Steam/Epic/Xbox e atualizações OTA com validação SHA-256).

---

## O que você precisa fazer 1 única vez (5 minutos, custo R$ 0)

### Passo 1 — Criar seu repositório no GitHub
1. Acesse [github.com/new](https://github.com/new) e crie um repositório **público** (ex.: `seu-usuario/prancheta-pro`).
   > *Por que público?* Porque o GitHub Releases hospeda seus arquivos `.zip`, `manifest.json` e `.dll` gratuitamente e sem necessidade de login para seus usuários baixarem atualizações automáticas!
   > *(Se preferir manter o código-fonte privado, basta criar um repositório público vazio só para Releases, ex.: `seu-usuario/prancheta-pro-releases`, e publicar os arquivos lá com `publish_release.ps1`.)*

### Passo 2 — Ligar o Auto-Updater ao seu repositório
Abra [update_config.json](update_config.json) na raiz do projeto e coloque o nome do seu repositório:
```json
{
  "auto_check": true,
  "github_repo": "SEU-USUARIO/prancheta-pro",
  "manifest_url": "",
  "channel": "stable"
}
```

### Passo 3 — Enviar o projeto para o GitHub (se for usar CI/CD automático)
1. Instale o [Git for Windows](https://git-scm.com/download/win) (se ainda não tiver).
2. Copie a DLL mais recente para `assets/FM27AssistantPlugin.dll` (para o GitHub Actions incluí-la no pacote).
3. No PowerShell, dentro da pasta `fm27-assistant`:
   ```powershell
   git init
   git add .
   git commit -m "Prancheta PRO v2.2.0 - Lancamento inicial"
   git branch -M main
   git remote add origin https://github.com/SEU-USUARIO/prancheta-pro.git
   git push -u origin main
   ```

---

## Como lançar atualizações futuras (100% automatizado!)

### Opção A — Automação Total via GitHub Actions (Recomendada)
Sempre que você fizer uma melhoria ou atualizar a DLL para um novo patch do FM27:
```powershell
git add .
git commit -m "Compatibilidade patch FM27 + melhorias"
git push
git tag v2.3.0
git push origin v2.3.0
```
Em ~3 minutos, o workflow [release.yml](.github/workflows/release.yml) faz **TUDO sozinho na nuvem**:
1. Compila o frontend 100% offline, o `PranchetaPRO.exe` e o `fm27-core.exe`.
2. Gera `PranchetaPRO-v2.3.0-Win64.zip`, `dist-v2.3.0.zip` e `manifest.json` com hashes **SHA-256**.
3. Publica a Release no GitHub automaticamente.
4. **Todos os seus usuários** recebem o aviso **`v2.3.0 disponível`** dentro do Prancheta PRO e atualizam em 1 clique!

### Opção B — Build Local (se preferir código privado)
Rode 1 comando local:
```powershell
.\publish_release.ps1 -Version "2.3.0" -BaseUrl "https://github.com/SEU-USUARIO/prancheta-pro-releases/releases/download/v2.3.0" -Notes "Compatibilidade com novo patch do FM27"
```
E arraste os 4 arquivos gerados em `release/` (`PranchetaPRO-v2.3.0-Win64.zip`, `dist-v2.3.0.zip`, `manifest.json` e `FM27AssistantPlugin.dll`) para a Release no GitHub.

---

## Checklist rápido antes de mandar o primeiro link para os usuários
- [x] App 100% offline (zero dependência de internet após instalar)
- [x] Auto-detecção do FM27 para **Steam**, **Epic Games** e **Xbox / Game Pass**
- [x] Tela de boas-vindas guiada para novos usuários instalarem o plugin em 1 clique
- [x] Auto-updater OTA (Hot-Patch ~120 KB + Atualização Completa + SHA-256)
- [x] Escudo anti-lesões exclusivo em dias de jogo + 12 módulos ao vivo
- [ ] **Sua única ação:** preencher `"github_repo"` no `update_config.json`, gerar a build final (ou subir no GitHub) e compartilhar o link da Release `v2.2.0`!

### Dica sobre Windows SmartScreen
Todo `.exe` novo sem certificado pago (EV Code Signing) exibe na primeira execução o aviso azul *"O Windows protegeu o computador"*. Isso é normal em ferramentas independentes — avise na página de download para clicarem em **Mais informações → Executar assim mesmo**. Quando o app ganhar escala, você pode assinar o `.exe` via **Microsoft Azure Trusted Signing** (~US$ 10/mês) para remover o aviso completamente.
