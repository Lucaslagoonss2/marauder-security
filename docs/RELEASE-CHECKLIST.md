# Checklist de publicação

Use esta lista antes de cada commit de release ou publicação pública.

## Evidências visuais

- [x] `marauder-security-banner.png` — arte ilustrativa da capa.
- [x] `hardware-overview.jpg` — foto do conjunto ESP32, LCD e TUI.
- [x] `lcd-display.jpg` — detalhe do LCD.
- [x] `tui-v05.png` — TUI V05.
- [x] `live-audit.png` — LIVE AUDIT.
- [x] `web-dashboard.png` e `web-dashboard-details.png` — painel Web RX-only.
- [x] `lab-mode.png` — cenário sintético.
- [x] `docs/visuals/README.md` descreve a origem e os limites de cada imagem.

Revise SSIDs, BSSIDs, usuários, caminhos locais e metadados das imagens antes de compartilhar. O proprietário autorizou manter os identificadores das próprias redes de teste, mas isso não deve ser interpretado como autorização para divulgar dados de terceiros.

## Conteúdo e qualidade

- [ ] Confirmar links relativos, nomes dos arquivos e renderização do README no GitHub.
- [ ] Substituir informações de clone por URL pública correta, caso necessário.
- [ ] Revisar PT/EN para manter o mesmo escopo e as mesmas limitações.
- [ ] Executar testes host, TUI e Web em um ambiente que permita loopback.
- [ ] Revisar alterações pendentes e executar `git diff --check`.
- [ ] Revisar `git status` e inspecionar todos os arquivos não rastreados antes de `git add`.

## Firmware e dados locais

- [ ] Inspecionar `firmware/candidates/` antes de decidir se qualquer arquivo pertence ao repositório público.
- [ ] Não incluir backups de flash, `.bin`, `.elf`, dumps, logs domésticos, CSV/JSONL reais, credenciais, `.venv/`, caches ou temporários sem decisão explícita.
- [ ] Se firmware for publicado em release separado, revisar licença, proveniência, dependências, hashes e documentação de gravação separadamente.
- [ ] Não alegar detecção real de deauth/flood: esses eventos permanecem sintéticos no LAB MODE.
- [ ] Preservar `LICENSE`, `THIRD_PARTY_NOTICES.md` e avisos por componente.

## Prontidão de release

- [x] Build e upload manuais do firmware reportados pelo mantenedor em 10/12/2026.
- [x] Teste prático de TUI V05, LIVE AUDIT, LCD, Web RX-only e cenário `inventory-change` reportado em 10/12/2026.
- [ ] Reproduzir o build a partir de manifesto versionado.
- [ ] Confirmar F11, F12 e exportações em teste dedicado.
- [ ] Finalizar testes HTTP fora de sandbox que bloqueie loopback.
- [ ] Validar Windows/macOS em máquinas reais antes de declarar suporte estável.
- [ ] Criar tag de release somente após resolver os itens aplicáveis.

## Texto curto para GitHub

Ferramentas Python para observação passiva de Wi-Fi com ESP32, análise defensiva de inventário, TUI V05, LIVE AUDIT, painel serial Web RX-only e LAB MODE offline com dados sintéticos.

## Nota de evolução

O projeto está em desenvolvimento contínuo. Correções, melhorias de usabilidade, compatibilidade e documentação serão adicionadas conforme testes e revisões forem concluídos.
