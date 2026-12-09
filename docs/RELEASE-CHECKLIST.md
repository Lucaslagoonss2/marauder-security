# Checklist de publicação

## Escopo de licença e terceiros

- [ ] Confirmar licença do checkout original Marauder e condições de redistribuição.
- [ ] Revisar licença e avisos de cada submódulo; não presumir que MIT do firmware cubra conteúdo externo.
- [ ] Confirmar proveniência/autoria e escopo da adaptação Cyberdeck UI; conservar o aviso MIT existente.
- [x] Proprietário autorizou MIT exclusivamente para o código original do software host; escopo registrado em `LICENSE` e nos READMEs.
- [ ] Atualizar URL do clone e versão após criação do repositório remoto.

## Higiene do repositório

- [ ] Revisar `git status` e permitir somente código-fonte, documentação, testes, scripts e avisos de terceiros aprovados.
- [ ] Não publicar backups de flash, binários privados, logs domésticos, CSV/JSONL reais, SSIDs/BSSIDs privados, credenciais, `.qa-backups/`, temporários, `.venv/` ou builds não aprovados.
- [ ] Revisar diffs e executar testes sem alegar resultados de hardware não realizados.
- [ ] Fazer capturas próprias da TUI em DEMO, LAB MODE offline e painel web demo. Não fabricar fotos, placas ou resultados; evitar dados Wi-Fi reais.
- [ ] Registrar hash/versão do firmware usado na validação física e anexar resultados somente após teste real.

## Prontidão técnica

- [ ] Todos os testes automatizados executados em ambiente que permita sockets loopback.
- [ ] Checklist de hardware V05 concluído.
- [ ] Reproduzir instalação limpa em clone fora do diretório de desenvolvimento.
- [ ] Validar textos PT/EN e links relativos.

## Texto curto para GitHub

Ferramentas Linux de observação passiva com ESP32, análise de inventário Wi-Fi e laboratório offline de eventos sintéticos, com TUI, LIVE AUDIT e painel serial RX-only.

## Rascunho para LinkedIn

Estou preparando o MARAUDER SECURITY, um projeto open source de ferramentas Linux para observação passiva de redes Wi-Fi com ESP32 e análise defensiva de inventário.

A versão de staging reúne uma TUI em terminal, LIVE AUDIT com exportação de evidências, uma bridge web serial estritamente RX-only e um LAB MODE offline com eventos sintéticos claramente identificados. O laboratório demonstra como interpretar mudanças de inventário e padrões de eventos sem transmitir quadros ou interagir com redes reais.

O foco é segurança por padrão, portabilidade Linux e transparência sobre limites: SSIDs repetidos ou sinais fracos não provam vulnerabilidade, e o firmware atual não expõe métricas suficientes para afirmar detecção real de eventos de desautenticação/flood.

A validação física da V05 e a decisão final da licença do host ainda estão pendentes. Publicarei resultados e capturas somente depois dessas revisões.

#ESP32 #EmbeddedSystems #CyberSecurity #OpenSource #Linux #DefensiveSecurity
