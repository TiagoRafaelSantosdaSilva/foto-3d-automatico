# Foto → 3D → STL automático (sem tokens do Bruce)

Estrutura para o Tiago gerar modelo 3D de uma foto e baixar o ZIP com STL
pra Bambu Lab A1 Mini, sem o Bruce no meio e sem pagar nada.

## Como funciona (sequência)
1. **Página** (`site/index.html`, Cloudflare Pages `modelo-3d-tiago`):
   escolhe a foto → mostra o modelo girando → converte GLB→STL **no próprio
   aparelho** (Three.js) → baixa `Modelo_3D_Bambu_A1_Mini.zip`
   (`01_Modelo_Completo_A1_Mini.stl` + `LEIA-ME.txt`).
2. **Worker** (`worker/worker.js`, `foto-3d-tiago`): guarda a chave gratuita
   do three.ws como **secret** e faz proxy só das rotas grátis do Forge
   (upload assinado, gerar tier `standard`, status). Tier `high`, carteira e
   pagamento nunca são repassados.
3. **three.ws Forge** gera o GLB na fila grátis (conta `tiagorafael831`).
4. **Reserva**: `.github/workflows/converter.yml` converte GLB→STL no
   GitHub Actions (trimesh) se a conversão no celular falhar.

## Regras de impressão embutidas
- Nenhum eixo passa de **175 mm** (mesa 180×180×180); altura padrão 160 mm.
- Base em **Z = 0**, modelo já em pé, centrado em X/Y.
- Perfil sugerido no LEIA-ME: camada 0,20, 3 paredes, infill 10–15%
  giroide, tree supports, brim 5 mm, PLA bico 0,4.

## O que falta para ligar (1 passo, mãos do Tiago/Bruce no navegador)
A API do three.ws **não é anônima para foto** (testado 2026-12-23:
`POST /api/forge-upload` e `POST /api/forge` com `image_urls` retornam
`401 sign_in_required`, com link para `/dashboard/api-keys`).
1. Logado como `tiagorafael831`, abrir https://three.ws/dashboard/api-keys
   e criar uma chave de API gratuita (sem carteira/cartão; se pedir
   pagamento, parar).
2. Colar a chave **direto** como secret `THREE_WS_API_KEY` do Worker
   `foto-3d-tiago` na Cloudflare (nunca no chat). Opcional: secret `PIN`
   para exigir PIN na página e proteger a cota.
3. Abrir a página, enviar uma foto e testar de ponta a ponta.

## Limites honestos
- Fila grátis compartilhada: pode dar 429 (a página espera e tenta de novo)
  e a regra do three.ws pode mudar. Não é SLA.
- Modelo de foto por IA: base é o ponto mais baixo da malha (brim ajuda);
  detalhes finos podem pedir suporte/limpeza. Watertight depende da malha
  gerada (a primeira, manual, era fechada).
- Reserva Hugging Face (Hunyuan3D-2.1 ZeroGPU) também exige token gratuito
  próprio; TripoSR oficial estava em `RUNTIME_ERROR` em 2026-12-23.
