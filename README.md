# DBOGame Level Tracker

Monitor inicial para:
- Observador
- Satoshi Nakamoto
- Senju Akashi
- galaxy
- CaRaCu

Consulta os perfis públicos do DBOGame, compara level/experiência, detecta mortes novas e salva histórico em `data/state.json`.

## Configuração
1. Crie um repositório GitHub (público para evitar consumir a franquia mensal de Actions de repositórios privados).
2. Envie todos os arquivos deste projeto.
3. No Discord, crie um canal e em **Editar canal > Integrações > Webhooks**, crie um webhook e copie a URL.
4. No GitHub, abra **Settings > Secrets and variables > Actions > New repository secret**.
   - Name: `DISCORD_WEBHOOK_URL`
   - Secret: cole a URL do webhook.
5. Em **Actions**, habilite os workflows e execute `DBOGame Tracker` manualmente uma vez.
6. Veja o resultado em Actions > execução > logs.

## Importante
- A primeira execução apenas cria a linha de base; não anuncia mortes antigas.
- O cron é a cada 5 minutos, mas o GitHub pode atrasar execuções agendadas.
- O monitoramento de todos os jogadores ainda depende de descobrir uma listagem pública completa. Este código monitora os cinco nomes configurados.
- O site pode alterar o HTML; se isso ocorrer, será necessário ajustar o parser.
- Não coloque a URL do webhook dentro do código nem publique-a. Ela é uma credencial privada.
- Repositórios públicos expõem o código, mas o secret do GitHub não fica visível no código nem nos logs, desde que não seja impresso.
